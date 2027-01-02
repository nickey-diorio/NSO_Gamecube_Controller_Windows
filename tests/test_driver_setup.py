import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import driver_setup as ds


class TestDriverSetup(unittest.TestCase):
    def test_parse_empty(self):
        st = ds.parse_pnputil_devices("Microsoft PnP Utility\n\nInstance ID: USB\\VID_1234&PID_5678\\1\n")
        self.assertFalse(st["present"])
        self.assertFalse(st["mi01_winusb_ready"])
        self.assertFalse(st["mi00_wrong_driver"])

    def test_parse_connected_ready(self):
        sample = """
Instance ID:                USB\\VID_057E&PID_2073&MI_00\\7&1234&0&0000
Device Description:         USB Input Device
Class Name:                 HIDClass
Driver Name:                input.inf

Instance ID:                USB\\VID_057E&PID_2073&MI_01\\7&1234&0&0001
Device Description:         Nintendo Switch 2 GC (Interface 1)
Class Name:                 USBDevice
Driver Name:                winusb.inf
"""
        st = ds.parse_pnputil_devices(sample)
        self.assertTrue(st["present"])
        self.assertEqual(st["mi00_driver"], "input.inf")
        self.assertEqual(st["mi01_driver"], "winusb.inf")
        self.assertTrue(st["mi01_winusb_ready"])
        self.assertFalse(st["mi00_wrong_driver"])

    def test_parse_mi00_wrong_driver_warning(self):
        sample = """
Instance ID:                USB\\VID_057E&PID_2073&MI_00\\7&1234&0&0000
Class Name:                 USBDevice
Driver Name:                winusb.inf

Instance ID:                USB\\VID_057E&PID_2073&MI_01\\7&1234&0&0001
Class Name:                 USBDevice
Driver Name:                unknown
"""
        st = ds.parse_pnputil_devices(sample)
        self.assertTrue(st["present"])
        self.assertTrue(st["mi00_wrong_driver"])
        self.assertFalse(st["mi01_winusb_ready"])

    def test_verify_sha256(self):
        with tempfile.NamedTemporaryFile(delete=False) as tf:
            tf.write(b"hello")
            p = tf.name
        try:
            self.assertTrue(ds.verify_sha256(p, "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"))
            self.assertFalse(ds.verify_sha256(p, "0" * 64))
        finally:
            os.remove(p)

    def test_parse_zadig_oem_inf(self):
        sample = """
Instance ID:                USB\\VID_057E&PID_2073&MI_00\\7&1234&0&0000
Class Name:                 HIDClass
Driver Name:                input.inf

Instance ID:                USB\\VID_057E&PID_2073&MI_01\\7&1234&0&0001
Class Name:                 USBDevice
Driver Name:                oem42.inf
"""
        st = ds.parse_pnputil_devices(sample)
        self.assertTrue(st["present"])
        self.assertTrue(st["mi01_winusb_ready"])
        self.assertFalse(st["mi00_wrong_driver"])

    def test_bundled_msi_found_on_dev_machine(self):
        msi = ds.get_bundled_vigembus_msi()
        self.assertIsNotNone(msi)
        self.assertTrue(os.path.isfile(msi))


if __name__ == "__main__":
    unittest.main()
