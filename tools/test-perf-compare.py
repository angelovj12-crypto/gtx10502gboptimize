import csv
import runpy
import tempfile
import unittest
from pathlib import Path

analyze = runpy.run_path(str(Path(__file__).with_name("perf-compare.py")))["analyze"]

class Metrics(unittest.TestCase):
    def test_true_low_distinct_from_p99_and_counts(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)/"run.csv"
            time = 0
            with p.open("w",newline="") as f:
                w = csv.writer(f)
                w.writerow(["elapsed_us","window","frame_us","native_present_ok_total","generated_present_ok_total","present_nonzero_total","local_used_bytes"])
                for i in range(101):
                    us = 100000 if i == 100 else 20000
                    time += us
                    w.writerow([time,1,us,i,i,0,1048576 if i%10==0 else ""])
            with p.with_suffix(".cpu.csv").open("w",newline="") as f:
                w=csv.writer(f); w.writerow(["elapsed_us","phase","total_ns","total_calls"])
                w.writerows([(20000,"mesh",0,0),(time,"mesh",100000000,100)])
            r=analyze(p,start=0)
            self.assertEqual(r["p99_ms"],20)
            self.assertEqual(r["true_1pct_low_fps"],10)
            self.assertEqual(r["title_frames"],100)
            self.assertAlmostEqual(r["application_present_fps"],2*r["native_present_fps"])
            self.assertEqual(r["cpu_phases"]["mesh"]["us_per_native_present"],1000)
            self.assertEqual(r["local_used_bytes"]["max_mib"],1)
            with self.assertRaises(ValueError):
                analyze(p,tail=100)

    def test_reject_mixed_windows_and_resets(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"run.csv"
            p.write_text("elapsed_us,window,frame_us,native_present_ok_total\n1,1,1,0\n2,1,1,2\n3,2,1,0\n4,1,2,1\n")
            with self.assertRaises(ValueError):
                analyze(p,start=0)
            p.write_text("elapsed_us,window,frame_us,native_present_ok_total\n1,1,1,3\n2,1,1,2\n3,1,1,0\n")
            with self.assertRaises(ValueError):
                analyze(p,start=0)
if __name__=="__main__":
    unittest.main()
