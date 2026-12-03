import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from record import Clock, DATASET_FIELDS, SERIAL_FIELDS, dataset_row, parse_sample, progress_message

VALID = "125,50,10,-5,0,0,1,0,0,0,1"

class RecorderTests(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(len(SERIAL_FIELDS), 11)
        self.assertEqual(DATASET_FIELDS[-2:], ["label", "session_id"])
        self.assertEqual(len(DATASET_FIELDS), 13)

    def test_valid(self):
        parsed = parse_sample(VALID)
        self.assertEqual(parsed[0], 125)
        self.assertTrue(parsed[2])
        self.assertEqual(dataset_row(parsed, "EDGE", "s1", True)[-2:], ["EDGE", "s1"])

    def test_transitions(self):
        self.assertEqual(dataset_row(parse_sample(VALID), "EDGE", "s1", False)[-2], "")

    def test_invalid_never_labeled(self):
        for line in [VALID.replace(",50,", ",nan,"), VALID.replace(",50,", ",401,"),
                     VALID[:-1] + "0", VALID.replace(",10,", ",inf,")]:
            parsed = parse_sample(line)
            self.assertFalse(parsed[2])
            self.assertEqual(dataset_row(parsed, "SAFE_FLOOR", "s1", True)[-2], "")

    def test_ignore_bad_lines(self):
        for line in ["# diagnostic", "# FUSION t_ms=125 bno_pitch_deg=8.0 bno_roll_deg=-6.0", ",".join(SERIAL_FIELDS), "", "1,2,3", VALID[:-1]+"2",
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
