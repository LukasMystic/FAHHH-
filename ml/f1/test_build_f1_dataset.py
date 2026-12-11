"""Tests for build_f1_dataset.py. Run from the repo root: python3 -m unittest ml/f1/test_build_f1_dataset.py

1. The 5 Dec logs still give a byte-identical f1_rows.csv (old firmware format unchanged).
2. New firmware format in Bluetooth logs (echo_ok and valid columns); unlabelled lines are never labelled,
   but their timestamps still split a session when the cane reboots.
3. CSV files written by firmware/stage3_logging/tools/record.py (laptop labelling).
4. The Bluetooth format must be stated on the command line.
"""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_f1_dataset as b  # noqa: E402

IMU = "-12.8614,-152.1153,0.23706,-0.48560,-0.91772,10.9237,-24.4351,-62.7481"
RECORDER_HEADER = ("t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,"
                   "echo_ok,valid,label,session_id")


def build(files, fmt="new"):
    """Write files into a temp log folder, run the converter, return the output rows as dicts."""
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for name, text in files.items():
            (d / name).write_text(text)
        out = d / "out.csv"
        b.main(d, out, fmt)
        with open(out, newline="") as f:
            return list(csv.DictReader(f))


class OldLogsUnchanged(unittest.TestCase):
    def test_5_dec_dataset_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "f1_rows.csv"
            b.main(HERE / "data" / "raw", out, "old")
            self.assertEqual(out.read_bytes(), (HERE / "data" / "f1_rows.csv").read_bytes())


class NewFirmwareBluetoothLog(unittest.TestCase):
    def test_echo_and_imu_flags(self):
        rows = build({"serial_20270101_090000.txt": "\n".join([
            f"09:00:00.100 1000,55.5,{IMU},1,1,1",       # echo, IMU ok, SAFE_FLOOR key
            f"09:00:00.225 1125,nan,{IMU},0,1,1",        # no echo: kept, echo_ok 0
            f"09:00:00.350 1250,55.0,{IMU},1,0,1",       # firmware says IMU fault: imu_ok 0 even if values look finite
            f"09:00:00.475 1375,nan,{IMU},1,1,1",        # echo_ok 1 with no distance: corrupted, dropped
            f"09:00:00.600 1500,450.0,{IMU},0,1,1",      # echo_ok 0 needs nan (record.py rule): dropped
            f"09:00:00.725 1625,-1.0,{IMU},0,1,1",       # same
            "# a debug line",
        ]) + "\n"})
        self.assertEqual([r["t_ms"] for r in rows], ["1000", "1125", "1250"])
        self.assertEqual([(r["echo_ok"], r["imu_ok"]) for r in rows], [("1", "1"), ("0", "1"), ("1", "0")])
        self.assertEqual({r["session_id"] for r in rows}, {"20270101_090000"})
        self.assertEqual([r["label"] for r in rows], ["", "", "SAFE_FLOOR"])   # 0.25 s settle, as before

    def test_unlabelled_rows_are_never_labelled(self):
        """Review case (#27): 10 new-format rows with no label key. valid=1 must not be read as SAFE_FLOOR."""
        lines = [f"09:00:{i:02d}.000 {1000 + 125 * i},55.5,{IMU},1,1" for i in range(10)]
        rows = build({"serial_20270101_100000.txt": "\n".join(lines) + "\n"})
        self.assertEqual(rows, [])

    def test_only_rows_with_a_key_are_kept(self):
        rows = build({"serial_20270101_110000.txt": "\n".join([
            f"1000,55.5,{IMU},1,1",                      # no key: skipped
            f"1125,55.5,{IMU},1,1,2",                    # EDGE key
            f"1500,55.5,{IMU},1,1,2",
        ]) + "\n"})
        self.assertEqual([r["t_ms"] for r in rows], ["1125", "1500"])
        self.assertEqual([r["label"] for r in rows], ["", "EDGE"])            # settle after the first key

    def test_reboot_is_found_when_the_rows_after_it_have_no_key(self):
        """Review case (#27): the cane reboots and its first rows have no key. The restart must still split the
        session, or labelled rows from the second boot would join the first boot's session."""
        rows = build({"serial_20270101_120000.txt": "\n".join(
            [f"{t},55.5,{IMU},1,1,1" for t in (1000, 1125, 1250, 1375)]          # boot 1, SAFE_FLOOR
            + [f"{t},55.5,{IMU},1,1" for t in (100, 225, 350)]                  # reboot: clock back to 100, no key
            + [f"{t},55.5,{IMU},1,1,2" for t in (1500, 1625, 1750)]             # keys again, t past boot 1's last t
        ) + "\n"})
        self.assertEqual([r["t_ms"] for r in rows], ["1000", "1125", "1250", "1375", "1500", "1625", "1750"])
        self.assertEqual([r["session_id"] for r in rows],
                         ["20270101_120000"] * 4 + ["20270101_120000_p2"] * 3)
        self.assertEqual([r["label"] for r in rows],
                         ["", "", "SAFE_FLOOR", "SAFE_FLOOR", "", "", "EDGE"])  # boot 2 settles from its first key

    def test_a_gap_with_no_key_restarts_the_settle(self):
        rows = build({"serial_20270101_130000.txt": "\n".join([
            f"1000,55.5,{IMU},1,1,1", f"1250,55.5,{IMU},1,1,1",              # SAFE_FLOOR, settled at 1250
            f"1375,55.5,{IMU},1,1",                                          # no key
            f"1500,55.5,{IMU},1,1,1", f"1750,55.5,{IMU},1,1,1",              # same key again: settles again
        ]) + "\n"})
        self.assertEqual([r["label"] for r in rows], ["", "SAFE_FLOOR", "", "SAFE_FLOOR"])
        self.assertEqual({r["session_id"] for r in rows}, {"20270101_130000"})


class RecorderCsv(unittest.TestCase):
    def csv_text(self, rows):
        return RECORDER_HEADER + "\n" + "\n".join(rows) + "\n"

    def test_labels_flags_and_sessions(self):
        rows = build({"walk1.csv": self.csv_text([
            f"1000,55.5,{IMU},1,1,EDGE,s030",
            f"1125,nan,{IMU},0,1,EDGE,s030",              # no echo keeps its label
            f"1250,55.0,{IMU},1,0,,s030",                  # record.py left IMU-fault rows unlabelled
            f"1375,nan,{IMU},1,1,EDGE,s030",              # inconsistent flags: dropped
            f"1400,450.0,{IMU},0,1,EDGE,s030",            # echo_ok 0 needs nan: dropped
            f"500,60.0,{IMU},1,1,SAFE_FLOOR,s030",        # cane clock restarted: new part
        ])})
        self.assertEqual([r["t_ms"] for r in rows], ["1000", "1125", "1250", "500"])
        # labels are kept as recorded: no second 0.25 s settle on top of record.py's
        self.assertEqual([r["label"] for r in rows], ["EDGE", "EDGE", "", "SAFE_FLOOR"])
        self.assertEqual([(r["echo_ok"], r["imu_ok"]) for r in rows],
                         [("1", "1"), ("0", "1"), ("1", "0"), ("1", "1")])
        self.assertEqual([r["session_id"] for r in rows], ["s030", "s030", "s030", "s030_p2"])

    def test_label_corrections_apply_to_recorder_files(self):
        rows = build({
            "walk2.csv": self.csv_text([f"1000,55.5,{IMU},1,1,SAFE_FLOOR,s031",
                                        f"1125,40.0,{IMU},1,1,SAFE_FLOOR,s031"]),
            "label_corrections.csv": "file,from_t_ms,to_t_ms,new_label,status,note\n"
                                     "walk2.csv,1100,end,EDGE,confirmed,test\n",
        })
        self.assertEqual([r["label"] for r in rows], ["SAFE_FLOOR", "EDGE"])

    def test_other_csv_files_are_skipped(self):
        rows = build({"notes.csv": "a,b\n1,2\n"})
        self.assertEqual(rows, [])

    def test_same_columns_as_before(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.csv"
            (Path(d) / "w.csv").write_text(self.csv_text([f"1000,55.5,{IMU},1,1,EDGE,s032"]))
            b.main(d, out, "old")                      # record.py files are read in either mode
            header = out.read_text().splitlines()[0]
        self.assertEqual(header, (HERE / "data" / "f1_rows.csv").read_text().splitlines()[0])


class CommandLine(unittest.TestCase):
    def test_format_must_be_stated(self):
        with tempfile.TemporaryDirectory() as d:
            run = subprocess.run([sys.executable, str(HERE / "build_f1_dataset.py"), d, str(Path(d) / "o.csv")],
                                 capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("--bluetooth-format", run.stderr)


if __name__ == "__main__":
    unittest.main()
