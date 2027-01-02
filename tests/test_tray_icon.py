import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tray_icon as ti


class TestTrayIconHelpers(unittest.TestCase):
    def test_truncate_tip_short(self):
        self.assertEqual(ti.truncate_tip("NSO GC Bridge - Connected"), "NSO GC Bridge - Connected")

    def test_truncate_tip_strips_newlines(self):
        self.assertEqual(ti.truncate_tip("Line 1\r\nLine 2"), "Line 1  Line 2")

    def test_truncate_tip_caps_length(self):
        long_text = "A" * 200
        out = ti.truncate_tip(long_text, limit=127)
        self.assertEqual(len(out), 127)
        self.assertTrue(out.endswith("..."))

    def test_menu_items_stopped(self):
        items = ti.build_menu_items(False)
        labels = [lbl for cid, lbl in items if cid is not None]
        self.assertEqual(labels, ["Open Window", "Start Bridge", "Exit"])

    def test_menu_items_running(self):
        items = ti.build_menu_items(True)
        labels = [lbl for cid, lbl in items if cid is not None]
        self.assertEqual(labels, ["Open Window", "Stop Bridge", "Exit"])

    def test_tray_icon_struct_size(self):
        if ti.is_supported():
            # Ensure NOTIFYICONDATAW compiles and has a sane non-zero size on Windows
            self.assertGreaterEqual(ti.ctypes.sizeof(ti.NOTIFYICONDATAW), 900)


if __name__ == "__main__":
    unittest.main()
