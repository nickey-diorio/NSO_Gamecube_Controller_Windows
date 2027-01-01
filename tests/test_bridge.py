import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nso_gc_bridge as br


class TestCalibrationAndDecoding(unittest.TestCase):
    def test_axis_cal_bounds(self):
        self.assertFalse(br.AxisCal(0, 0, 0).valid())
        self.assertFalse(br.AxisCal(5, 1000, 1000).valid())
        self.assertFalse(br.AxisCal(2048, 10, 1000).valid())
        self.assertTrue(br.AxisCal(2048, 1400, 1400).valid())

    def test_parse_stick_cal_blank_and_valid(self):
        self.assertIsNone(br.parse_stick_cal(bytes([0xFF] * 9)))
        self.assertIsNone(br.parse_stick_cal(bytes([0x00] * 4)))
        # Pack neutral=(2048,2048), pos=(1400,1300), neg=(1350,1250)
        def pack(x, y):
            return bytes([x & 0xFF, ((x >> 8) & 0x0F) | ((y & 0x0F) << 4), (y >> 4) & 0xFF])
        raw = pack(2048, 2048) + pack(1400, 1300) + pack(1350, 1250)
        cx, cy = br.parse_stick_cal(raw)
        self.assertEqual((cx.neutral, cx.positive, cx.negative), (2048, 1400, 1350))
        self.assertEqual((cy.neutral, cy.positive, cy.negative), (2048, 1300, 1250))

    def test_conv_stick_deadzone_and_clamping(self):
        cals = (br.AxisCal(2048, 1400, 1400), br.AxisCal(2048, 1400, 1400))
        # Near center within deadzone -> (0, 0)
        x, y = br.conv_stick(2048 & 0xFF, ((2048 >> 8) & 0x0F) | ((2048 & 0x0F) << 4), 2048 >> 4, cals, 0.05)
        self.assertEqual((x, y), (0, 0))
        # Extreme deadzone does not divide by zero
        x2, y2 = br.conv_stick(0xFF, 0xFF, 0xFF, cals, 1.0)
        self.assertTrue(-32768 <= x2 <= 32767 and -32768 <= y2 <= 32767)

    def test_conv_trigger_jitter_and_max(self):
        self.assertEqual(br.conv_trigger(32, 32), 0)
        self.assertEqual(br.conv_trigger(33, 32), 0)
        self.assertEqual(br.conv_trigger(232, 32), 255)
        self.assertEqual(br.conv_trigger(250, 32), 255)

    def test_decode_report_buttons_and_clicks(self):
        d = bytearray(16)
        d[0] = br.GC_REPORT_ID
        d[3] = 0x02 | 0x20 | 0x10  # A + Z(RB) + R click
        d[4] = 0x08 | 0x10         # D-pad Up + L click
        d[5] = 0x01                # Home(Guide)
        # Centered sticks
        d[6], d[7], d[8] = 0x00, 0x08, 0x80
        d[9], d[10], d[11] = 0x00, 0x08, 0x80
        b, lt, rt, lx, ly, rx, ry = br.decode_report(bytes(d), br.Calibration(), 0.05)
        self.assertTrue(b & br.X_A)
        self.assertTrue(b & br.X_RB)
        self.assertTrue(b & br.X_UP)
        self.assertTrue(b & br.X_GUIDE)
        self.assertEqual((lt, rt), (255, 255))
        self.assertEqual((lx, ly, rx, ry), (0, 0, 0, 0))

    def test_decode_unified_report(self):
        d = bytearray(0x40)
        d[0] = br.UNIFIED_REPORT_ID
        d[5] = 0x08 | 0x40  # A + R click
        d[6] = 0x02         # Start
        d[7] = 0x40         # L click
        d[11], d[12], d[13] = 0x00, 0x08, 0x80
        d[14], d[15], d[16] = 0x00, 0x08, 0x80
        b, lt, rt, *_ = br.decode_unified(bytes(d), br.Calibration(), 0.05)
        self.assertTrue(b & br.X_A)
        self.assertTrue(b & br.X_START)
        self.assertEqual((lt, rt), (255, 255))

    def test_build_cmd(self):
        pkt = br.build_cmd(br.CMD_INIT, br.SUB_INIT_REPORT, b"\x0A\x00\x00\x00")
        self.assertEqual(pkt[:8], bytes([0x03, 0x91, 0x00, 0x0A, 0x00, 0x04, 0x00, 0x00]))
        self.assertEqual(pkt[8:], b"\x0A\x00\x00\x00")

    def test_rumble_sends_stop_on_close(self):
        sent = []
        r = br.Rumble(sent.append, interval=0.002)
        r.set_level(65535)
        time.sleep(0.03)
        r.close()
        self.assertTrue(any(p[2] == br.Rumble.ON for p in sent))
        self.assertEqual(sent[-1][2], br.Rumble.STOP)


if __name__ == "__main__":
    unittest.main()
