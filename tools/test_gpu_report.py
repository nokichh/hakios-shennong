"""Regression tests for GPU counter samples."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class GPUCounters(unittest.TestCase):
    def check_log(self, text):
        script = Path(__file__).with_name("gpu-report.py")
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "test.log"
            log.write_text(text)
            return subprocess.run(
                [sys.executable, str(script), str(log)],
                capture_output=True, text=True,
            )

    prefix = "sgpu: counters per busy cycle, the last 5 s: "

    def test_ab_flip_discards_continuations_of_warmup_sample(self):
        text = ("A/B: gmem A (first)\n"
                "sgpu: dcvs: warmup\n" + self.prefix + "busy 100 Mcycles; cp 1\n" +
                self.prefix + "busy 100 Mcycles; cp 2\n"
                "A/B: gmem B (flip)\n"
                "A/B: gmem A (return)\n"
                "sgpu: dcvs: warmup\n" + self.prefix + "busy 100 Mcycles; cp 3\n" +
                self.prefix + "(more) waves 99\n" +
                self.prefix + "busy 100 Mcycles; cp 4\n" +
                self.prefix + "(more) waves 5\n")
        result = self.check_log(text)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"counter waves +5\.00\b")
        self.assertRegex(result.stdout, r"counter cp +3\.00\b")

    def test_bandwidth_is_not_a_per_cycle_counter(self):
        text = self.prefix + "busy 120 Mcycles; cp 1.5 rd-ch0 250 MB/s wr-ch0 30 MB/s\n"
        result = self.check_log(text)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"counter rd-ch0 MB/s +250\.00")
        self.assertRegex(result.stdout, r"counter wr-ch0 MB/s +30\.00")
        self.assertNotRegex(result.stdout, r"counter (rd|wr)-ch0 +\d")
        self.assertRegex(result.stdout, r"counter cp +1\.50")

    def test_ignore_low_busy_continuation(self):
        text = (self.prefix + "busy 100 Mcycles; cp 2\n" +
                self.prefix + "busy 10 Mcycles; cp 9\n" +
                self.prefix + "(more) waves 9\n")
        result = self.check_log(text)
        self.assertNotIn("counter waves", result.stdout)
        self.assertRegex(result.stdout, r"counter cp +2\.00")


if __name__ == "__main__":
    unittest.main()
