"""ESPHome identity, build-order, and interrupted-operation regression tests; no devices."""
import asyncio
import base64
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
import prepare
import wion_flash as w
from test_wion_flash import bridge, final


class TestNativeIdentity(unittest.TestCase):
    def profile(self):
        return {'target_host':'192.0.2.20','hostname':'validation-000001',
                'mac':'38:2b:78:00:00:01','api_encryption_key':base64.b64encode(bytes(32)).decode(),
                'esphome_version':'2026.10.2'}

    def test_encrypted_read_only_identity_and_disconnect(self):
        profile=self.profile();client=Mock();client.connect=AsyncMock();client.disconnect=AsyncMock()
        client.device_info=AsyncMock(return_value=SimpleNamespace(mac_address=profile['mac'],
            name=profile['hostname'],esphome_version=profile['esphome_version']))
        factory=Mock(return_value=client)
        result=asyncio.run(w._verify_esphome_once(profile,factory))
        self.assertEqual(result['mac'],profile['mac'])
        self.assertEqual(factory.call_args.kwargs['noise_psk'],profile['api_encryption_key'])
        self.assertFalse(factory.call_args.kwargs['provide_time'])
        self.assertEqual(factory.call_args.kwargs['expected_mac'],'382b78000001')
        client.disconnect.assert_awaited_once()
        self.assertEqual({call[0] for call in client.method_calls},{'connect','device_info','disconnect'})

    def test_wrong_identity_or_version_always_disconnects(self):
        for field,value in [('mac_address','38:2b:78:00:00:02'),('name','other-plug'),('esphome_version','other-version')]:
            profile=self.profile();info=SimpleNamespace(mac_address=profile['mac'],name=profile['hostname'],esphome_version=profile['esphome_version']);setattr(info,field,value)
            client=Mock(connect=AsyncMock(),disconnect=AsyncMock(),device_info=AsyncMock(return_value=info))
            with self.subTest(field=field),self.assertRaises(w.Rejected):
                asyncio.run(w._verify_esphome_once(profile,lambda *a,**kw:client))
            client.disconnect.assert_awaited_once()

    def test_verification_timeout_never_uploads(self):
        with patch.object(w,'verification_preflight'),patch.object(w.time,'monotonic',side_effect=[0,200]),patch.object(w,'stock_upload') as upload:
            with self.assertRaisesRegex(w.Rejected,'do not replay'):w.verify_esphome(self.profile(),lambda *a,**kw:None)
            upload.assert_not_called()


class TestWriteGates(unittest.TestCase):
    def kit(self,folder,phases):
        p=Path(folder);p.chmod(0o700);images={}
        for name,data in [('bridge-user1.bin',bridge(1)),('bridge-user2.bin',bridge(2)),('esphome.bin',final())]:
            (p/name).write_bytes(data);images[name]={'sha256':w.digest(data)}
        profile={'schema':1,'firmware_target':'esphome','model':'RC-031W','mac':'38:2b:78:00:00:01',
                 'stock_firmware':'1.6.3','stock_identity':'ECO-78000001','stock_host':'192.0.2.10',
                 'target_host':'192.0.2.20','deployment_allowed':True,'images':images}
        w.private_json(p/'profile-private.json',profile)
        if phases:w.private_json(p/'journal-fixture.json',[{'phase':phase} for phase in phases])
        return ['--package',str(p),'--backup',str(p/'a.bin'),'--second-backup',str(p/'b.bin'),'--write','--outlets-empty']

    def test_convert_never_replays_start_or_unknown_phase(self):
        for phase in ('start_requested','loader_upload_started','commit_requested','unknown'):
            with tempfile.TemporaryDirectory() as folder:
                args=self.kit(folder,[phase])
                with patch.object(w,'verification_preflight'),patch.object(w,'discover') as discover,contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(w.Rejected,'Previous START'):w.main(['convert',*args])
                    discover.assert_not_called()

    def test_resume_rejects_unknown_install_and_staging_commit(self):
        for phases in ([],['start_requested','stage_verified'],['loader_upload_complete','commit_requested']):
            with tempfile.TemporaryDirectory() as folder:
                args=self.kit(folder,phases)
                with patch.object(w,'verification_preflight'),patch.object(w,'finish') as finish,contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(w.Rejected):w.main(['resume',*args])
                    finish.assert_not_called()

    def test_missing_verification_dependency_stops_before_factory_contact(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.kit(folder,[])
            with patch.object(w,'verification_preflight',side_effect=w.Rejected('missing dependency')),patch.object(w,'discover') as discover,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(w.Rejected):w.main(['convert',*args])
                discover.assert_not_called()

    def test_verify_command_reads_native_api_without_factory_or_loader(self):
        with tempfile.TemporaryDirectory() as folder:
            self.kit(folder,['commit_requested'])
            with patch.object(w,'verify_esphome') as verify,patch.object(w,'discover') as discover,patch.object(w,'finish') as finish,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(w.main(['verify','--package',folder,'--target-host','192.0.2.21']),0)
                self.assertEqual(verify.call_args.args[0]['target_host'],'192.0.2.21')
                discover.assert_not_called();finish.assert_not_called()

    def test_overlapping_process_lock_blocks_all_network(self):
        import fcntl,os
        with tempfile.TemporaryDirectory() as folder:
            args=self.kit(folder,[])
            fd=os.open(Path(folder)/'.operation.lock',os.O_CREAT|os.O_RDWR,0o600)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with patch.object(w,'discover') as discover,self.assertRaisesRegex(w.Rejected,'Another conversion'):
                    w.main(['convert',*args])
                discover.assert_not_called()
                equals_args=['--package='+folder,*args[2:]]
                with patch.object(w,'discover') as discover,self.assertRaisesRegex(w.Rejected,'Another conversion'):
                    w.main(['convert',*equals_args])
                discover.assert_not_called()
            finally:os.close(fd)


class TestBuilder(unittest.TestCase):
    def test_both_model_configs_retain_validated_pins_off_and_encryption(self):
        for model in ('RC-031W','SP-048W'):
            loader,firmware=prepare.configs(model,'fixture-000001','Example Plug','fixture-recovery','wl-000001')
            self.assertIn('device_discovery.h',loader)
            for text in ('GPIO15','GPIO13','ALWAYS_OFF','delayed_on_off: 30ms','api_encryption_key','ota_password','early_pin_init: false','board_flash_mode: dout'):
                self.assertIn(text,firmware)
            self.assertNotIn('web_server:',firmware)
            self.assertNotIn('bridge_secrets.h',firmware)

    def test_public_fetch_then_private_offline_compile_and_validate(self):
        with tempfile.TemporaryDirectory() as folder:
            kit=Path(folder)/'kit';calls=[]
            def run(command,**kw):
                network=command[command.index('--network')+1];values=json.loads((kit/'secrets.yaml').read_text());calls.append((network,values['wifi_ssid']))
                if command[-1]=='/config/link_bridge.py':
                    for bank in (1,2):(kit/f'bridge-user{bank}.bin').write_bytes(bridge(bank))
                if command[-1]=='/config/esphome.yaml' and network=='none':
                    name='fixture-000001';p=kit/'.esphome/build'/name/'.pioenvs'/name;p.mkdir(parents=True);(p/'firmware.ota.bin').write_bytes(final())
                return subprocess.CompletedProcess(command,0)
            args=['--directory',str(kit),'--model','RC-031W','--mac','38:2b:78:00:00:01','--stock-host','192.0.2.10','--target-host','192.0.2.20','--name','Fixture']
            with patch.object(prepare.subprocess,'run',side_effect=run),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(prepare.main(args,credentials=('test-network','example-pass')),0)
            self.assertEqual(calls,[('bridge','placeholder'),('bridge','placeholder'),('none','test-network'),('none','test-network'),('none','test-network')])
            _,profile,images=w.load_package(kit)
            self.assertEqual(set(images),{1,2,'esphome'})
            self.assertEqual(len(base64.b64decode(profile['api_encryption_key'])),32)
            self.assertTrue(w.check_private(kit/'secrets.yaml'))
            self.assertTrue(w.check_private(kit/'profile-private.json'))
            self.assertNotIn('web_password',profile)
