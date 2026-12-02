#!/usr/bin/env python3
"""Compile a private ESPHome conversion kit; never contacts or flashes a plug."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from wion_flash import Rejected, digest, mac, private_json, require, validate_bridge, validate_final
from private_files import private_directory
from plug_name import names

IMAGE = 'ghcr.io/esphome/esphome@sha256:4a918585150e95e7675be84a347384ff308fde1bd32d0e4472666e1252cc0e8f'
ESPHOME_VERSION = '2026.10.2'


def configs(model, hostname, friendly, recovery_ap, loader_name):
    require(model in ('RC-031W', 'SP-048W'), 'Unsupported model')
    def common(name):
        return f'''esphome:
  name: {name}
  friendly_name: {json.dumps(friendly)}
  includes:
    - wion_mac.h
  on_boot:
    priority: 1000
    then:
      - lambda: wion_preserve_mac();
esp8266:
  board: esp01_1m
  board_flash_mode: dout
  early_pin_init: false
  restore_from_flash: false
logger:
  baud_rate: 0
  level: WARN
wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
  reboot_timeout: 0s
  ap:
    ssid: {recovery_ap}
    password: !secret fallback_password
    ap_timeout: 30s
'''
    bridge = common(loader_name)
    bridge = bridge.replace('  includes:\n', '  libraries:\n    - ESP8266WebServer\n  includes:\n')
    bridge = bridge.replace('    - wion_mac.h\n', '    - wion_mac.h\n    - bridge_secrets.h\n    - bridge.h\n    - device_discovery.h\n')
    bridge += '''interval:
  - interval: 10ms
    then:
      - lambda: wion_bridge::loop();
'''
    # Register the bridge after network setup; only the final firmware operates the outlet.
    bridge = bridge.replace('    priority: 1000\n    then:\n      - lambda: wion_preserve_mac();',
        '    - priority: 1000\n      then:\n        - lambda: wion_preserve_mac();\n    - priority: -100\n      then:\n        - lambda: wion_bridge::setup();')
    final = common(hostname) + '''api:
  encryption:
    key: !secret api_encryption_key
  reboot_timeout: 0s
ota:
  - platform: esphome
    password: !secret ota_password
switch:
  - platform: gpio
    name: Outlet
    id: outlet
    pin: GPIO15
    restore_mode: ALWAYS_OFF
binary_sensor:
  - platform: gpio
    name: Button
    pin:
      number: GPIO13
      mode:
        input: true
        pullup: true
      inverted: true
    filters:
      - delayed_on_off: 30ms
    on_press:
      - switch.toggle: outlet
sensor:
  - platform: uptime
    name: Uptime
'''
    return bridge, final


def mac_header(address):
    array = ','.join('0x'+v for v in mac(address).split(':'))
    return f'''#pragma once
#include <ESP8266WiFi.h>
extern "C" {{
#include "user_interface.h"
}}
inline void wion_preserve_mac() {{
 WiFi.persistent(false);WiFi.mode(WIFI_STA);
 uint8_t address[6]={{{array}}};
 if(!wifi_set_macaddr(STATION_IF,address)){{WiFi.mode(WIFI_OFF);for(;;)delay(1000);}}
}}
'''


def main(argv=None, credentials=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--directory', required=True)
    cli.add_argument('--model', required=True, choices=['RC-031W','SP-048W'])
    cli.add_argument('--mac', required=True)
    cli.add_argument('--stock-host', required=True)
    cli.add_argument('--stock-mac', help='Factory interface MAC if different from station MAC')
    cli.add_argument('--target-host', required=True)
    cli.add_argument('--name', help='Friendly name; hostname includes unique station-MAC suffix')
    cli.add_argument('--ssid', help='Destination Wi-Fi; prompts if omitted')
    cli.add_argument('--cache', help='Trusted writable ESPHome dependency cache')
    args = cli.parse_args(argv)
    address = mac(args.mac)
    advertised = mac(args.stock_mac) if args.stock_mac else address
    friendly, hostname = names(args.name, address)
    recovery_ap = 'wion-' + address.replace(':', '')[-6:] + '-recovery'
    loader_name = 'wl-' + address.replace(':', '')[-6:]
    for host in (args.stock_host, args.target_host):
        require(re.fullmatch(r'[A-Za-z0-9.-]+', host), 'Use IP/hostname, not a URL')
    ssid = credentials[0] if credentials is not None else args.ssid or input('Destination Wi-Fi name: ')
    password = credentials[1] if credentials is not None else getpass.getpass('Destination Wi-Fi password (hidden): ')
    require(1 <= len(ssid.encode()) <= 32, 'Wi-Fi name must be 1..32 UTF-8 bytes')
    require(8 <= len(password.encode()) <= 63, 'WPA2 password must be 8..63 bytes')
    if credentials is None:
        require(getpass.getpass('Repeat Wi-Fi password: ') == password, 'Passwords differ')
    p = Path(args.directory).expanduser().resolve()
    require(not p.exists(), 'Use a new kit directory; existing kits are not overwritten')
    repo = next((parent for parent in Path(__file__).resolve().parents if (parent/'.git').exists()), None)
    require(not any((parent/'.git').exists() for parent in (p,*p.parents)) and (repo is None or repo not in p.parents),
            'Keep private packages outside the Git checkout')
    os.umask(0o077)
    private_directory(p)
    cache = Path(args.cache).expanduser().resolve() if args.cache else p/'cache'
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(cache != p and p not in cache.parents or cache == p/'cache', 'Use a separate cache directory')
    bridge_key, recovery, ota = [secrets.token_urlsafe(24) for _ in range(3)]
    api_key = base64.b64encode(secrets.token_bytes(32)).decode()
    def write(name, text):
        path = p/name;path.write_text(text);path.chmod(0o600)
    def run(command, log):
        with (p/log).open('w') as handle:
            result = subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT)
        require(result.returncode == 0, 'Build failed; see private '+str(p/log))
    def docker(network, tail):
        return ['docker','run','--rm','--platform','linux/amd64','--read-only',
                '--network',network,'--cap-drop','ALL','--security-opt','no-new-privileges',
                '--pids-limit','256','--cpus','2','--memory','2g',
                '--user',f'{os.getuid()}:{os.getgid()}',
                '--tmpfs','/tmp:rw,nosuid,nodev,size=1g',
                '--mount',f'type=bind,src={p},dst=/config',
                '--mount',f'type=bind,src={cache},dst=/cache',
                '-e','HOME=/tmp','-e','ESPHOME_ARDUINO8266_PREFIX=/cache/arduino8266',
                '-e','CCACHE_DISABLE=1','-e','PLATFORMIO_CORE_DIR=/config/.platformio',
                '--workdir','/config','--entrypoint','python',IMAGE,*tail]
    assets = Path(__file__).resolve().parent
    for name in ('bridge.h','link_bridge.py','device_discovery.h'):
        shutil.copyfile(assets/name,p/name);(p/name).chmod(0o600)
    private_json(p/'build-meta.json',{'hostname':loader_name})
    bridge, final = configs(args.model,hostname,friendly,recovery_ap,loader_name)
    write('bridge.yaml',bridge);write('esphome.yaml',final);write('wion_mac.h',mac_header(address))
    write('bridge_secrets.h','#pragma once\n#define WION_BRIDGE_KEY "placeholder-key"\n')
    private_json(p/'secrets.yaml',{'wifi_ssid':'placeholder','wifi_password':'placeholder-pass',
        'fallback_password':'placeholder-pass','api_encryption_key':base64.b64encode(bytes([1])*32).decode(),
        'ota_password':'placeholder-pass'})
    print('Prefetching public dependencies with placeholder credentials.', flush=True)
    for config in ('bridge','esphome'):
        run(docker('bridge',['-m','esphome','compile','/config/'+config+'.yaml']),config+'-public-build.txt')
    # Real credentials are written only after public dependencies are fetched.
    private_json(p/'secrets.yaml',{'wifi_ssid':ssid,'wifi_password':password,
        'fallback_password':recovery,'api_encryption_key':api_key,'ota_password':ota})
    write('bridge_secrets.h','#pragma once\n#define WION_BRIDGE_KEY '+json.dumps(bridge_key)+'\n')
    print('Compiling private images offline.', flush=True)
    run(docker('none',['-m','esphome','compile','/config/bridge.yaml']),'bridge-private-build.txt')
    run(docker('none',['/config/link_bridge.py']),'bridge-link-private.txt')
    run(docker('none',['-m','esphome','compile','/config/esphome.yaml']),'esphome-private-build.txt')
    build = p/'.esphome/build'/hostname/'.pioenvs'/hostname
    shutil.copyfile(build/'firmware.ota.bin',p/'esphome.bin')
    images = {}
    for bank in (1,2):
        name = f'bridge-user{bank}.bin';image=(p/name).read_bytes();validate_bridge(image,bank)
        images[name]={'bytes':len(image),'sha256':digest(image)}
    image=(p/'esphome.bin').read_bytes();validate_final(image)
    images['esphome.bin']={'bytes':len(image),'sha256':digest(image)}
    profile={'schema':1,'deployment_allowed':True,'firmware_target':'esphome',
             'model':args.model,'mac':address,'stock_firmware':'1.6.3',
             'stock_identity':'ECO-'+address.replace(':','')[-8:].upper(),
             'stock_host':args.stock_host,'stock_mac':advertised,'target_host':args.target_host,
             'target_ssid':ssid,'plug_name':friendly,'hostname':hostname,'bridge_key':bridge_key,
             'api_encryption_key':api_key,'ota_password':ota,'esphome_version':ESPHOME_VERSION,
             'recovery_ap':recovery_ap,'recovery_password':recovery,
             'images':images,'build_container':IMAGE}
    private_json(p/'profile-private.json',profile)
    print('Prepared '+str(p)+'; ESPHome bytes '+str(len(image))+'. No device was contacted.')
    print('Retain esphome.yaml, wion_mac.h and secrets.yaml for HA enrollment and future native OTA.')
    return 0


if __name__ == '__main__':
    try:
        main()
    except (Rejected,OSError,ValueError,EOFError,KeyboardInterrupt,subprocess.SubprocessError) as error:
        print('STOP: '+(str(error) if isinstance(error,Rejected) else type(error).__name__),file=sys.stderr)
        raise SystemExit(1)
