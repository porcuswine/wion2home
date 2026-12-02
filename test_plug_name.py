"""Display-name validation and stable per-device hostnames."""
import unittest
from unittest.mock import patch
import plug_name
import wion_flash as w


class TestNames(unittest.TestCase):
    def test_friendly_name_preserved_and_hostname_safe_unique(self):
        friendly,host=plug_name.names('  Patio Lights  ','38:2b:78:00:00:01')
        self.assertEqual((friendly,host),('Patio Lights','patio-lights-000001'))
        self.assertNotEqual(host,plug_name.names(friendly,'38:2b:78:00:00:02')[1])
        self.assertEqual(plug_name.names("Café & Dad's Plug",'38:2b:78:00:00:01')[1],'cafe-dad-s-plug-000001')
        self.assertLessEqual(len(plug_name.names('A'*31,'38:2b:78:00:00:01')[1]),31)

    def test_blank_control_and_utf8_overflow_rejected(self):
        for value in ['','  ','Lamp\nBad','Lamp\x00Bad','Lamp\u202eBad','é'*16,'x'*32]:
            with self.subTest(value=value),self.assertRaises(w.Rejected):plug_name.names(value,'38:2b:78:00:00:01')
        self.assertEqual(plug_name.names('é'*15,'38:2b:78:00:00:01')[0],'é'*15)

    def test_legacy_default_and_non_latin_hostname_fallback(self):
        self.assertEqual(plug_name.names(None,'38:2b:78:00:00:01'),('WiOn ESPHome Plug','wion-000001'))
        self.assertEqual(plug_name.names('灯','38:2b:78:00:00:01')[1],'wion-000001')
