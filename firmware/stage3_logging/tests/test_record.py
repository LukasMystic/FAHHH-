import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from record import Clock, DATASET_FIELDS, SERIAL_FIELDS, dataset_row, parse_sample, progress_message

VALID = "125,50,10,-5,0,0,1,0,0,0,1,1"
NO_ECHO = "250,nan,10,-5,0,0,1,0,0,0,0,1"
IMU_FAULT = "375,50,nan,nan,nan,nan,nan,nan,nan,nan,1,0"
NO_ECHO_IMU_FAULT = "500,nan,nan,nan,nan,nan,nan,nan,nan,nan,0,0"

class RecorderTests(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(len(SERIAL_FIELDS), 12)
        self.assertEqual(SERIAL_FIELDS[-2:], ["echo_ok", "valid"])
        self.assertEqual(DATASET_FIELDS, SERIAL_FIELDS + ["label", "session_id"])

    def test_valid(self):
        parsed = parse_sample(VALID)
        self.assertEqual(parsed[0], 125)
        self.assertTrue(parsed[2])
        self.assertEqual(dataset_row(parsed, "EDGE", "s1", True)[-2:], ["EDGE", "s1"])

    def test_transitions(self):
        for line in (VALID, NO_ECHO):
            self.assertEqual(dataset_row(parse_sample(line), "EDGE", "s1", False)[-2], "")

    def test_no_echo_is_labelable_with_healthy_imu(self):
        parsed = parse_sample(NO_ECHO)
        self.assertTrue(parsed[2])
        self.assertEqual(parsed[1][1], "nan")
        self.assertEqual(dataset_row(parsed, "EDGE", "s1", True)[-4:], ["0", "1", "EDGE", "s1"])

    def test_imu_fault_keeps_echo_but_clears_label(self):
        for line, distance, echo_ok in [(IMU_FAULT, "50", "1"), (NO_ECHO_IMU_FAULT, "nan", "0")]:
            with self.subTest(echo_ok=echo_ok):
                parsed = parse_sample(line)
                self.assertFalse(parsed[2])
                self.assertEqual(parsed[1][1], distance)
                self.assertEqual(dataset_row(parsed, "EDGE", "s1", True)[-4:], [echo_ok, "0", "", "s1"])

    def test_nonfinite_imu_overrides_claimed_validity(self):
        for line in (VALID, NO_ECHO):
            parsed = parse_sample(line.replace(",10,", ",inf,"))
            self.assertFalse(parsed[2])
            self.assertEqual(parsed[1][2], "nan")
            self.assertEqual(dataset_row(parsed, "EDGE", "s1", True)[-3:], ["0", "", "s1"])

    def test_contradictory_echo_is_skipped(self):
        for line in [VALID.replace(",50,", ",nan,"), VALID.replace(",50,", ",401,"),
                     NO_ECHO.replace(",nan,", ",50,"), NO_ECHO.replace(",nan,", ",inf,")]:
            self.assertIsNone(parse_sample(line))

    def test_ignore_bad_lines(self):
        for line in ["# diagnostic", "# FUSION t_ms=125 bno_pitch_deg=8.0 bno_roll_deg=-6.0", ",".join(SERIAL_FIELDS), "", "1,2,3", VALID[:-1] + "2",
                     VALID[:-3] + "2,1", VALID[:-2],
                     VALID.replace("125,", "-1,"), VALID.replace("125,", "4294967296,"),
                     VALID.replace(",50,", ",bad,")]:
            self.assertIsNone(parse_sample(line))

    def test_active_label_reminder(self):
        active = progress_message(40, 32, 1, 0, "EDGE")
        self.assertIn("active label=EDGE", active)
        self.assertIn("press 0 + Enter before moving", active)
        cleared = progress_message(40, 32, 1, 0, "")
        self.assertIn("active label=(unlabeled)", cleared)
        self.assertIn("select a label only once settled", cleared)

    def test_timestamp_reset_repeat_wrap(self):
        clock = Clock()
        clock.accept(125)
        clock.accept(250)
        with self.assertRaises(ValueError):
            clock.accept(250)
        with self.assertRaises(ValueError):
            clock.accept(0)

if __name__ == "__main__":
    unittest.main()
