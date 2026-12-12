import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tracker.py"


class TrackerTests(unittest.TestCase):
    def run_tracker(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            text=True,
            capture_output=True,
        )

    def test_calculates_remaining_and_percentage(self):
        result = self.run_tracker("--target", "1000", "--completed", "250")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Remaining: 750", result.stdout)
        self.assertIn("Progress:  25.00%", result.stdout)

    def test_caps_progress_at_100_percent(self):
        result = self.run_tracker("--target", "100", "--completed", "120")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Remaining: 0", result.stdout)
        self.assertIn("Progress:  100.00%", result.stdout)
        self.assertIn("Recorded target reached", result.stdout)

    def test_rejects_zero_and_negative_target(self):
        for target in ("0", "-1"):
            with self.subTest(target=target):
                result = self.run_tracker("--target", target, "--completed", "0")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Target harus", result.stderr)

    def test_rejects_negative_completed(self):
        result = self.run_tracker("--target", "100", "--completed", "-1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Progres harus", result.stderr)

    def test_rejects_nan_and_infinite_values(self):
        for value in ("nan", "inf", "-inf"):
            with self.subTest(target=value):
                result = self.run_tracker(f"--target={value}", "--completed", "0")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("angka terbatas", result.stderr)
            with self.subTest(completed=value):
                result = self.run_tracker("--target", "100", f"--completed={value}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("angka terbatas", result.stderr)


if __name__ == "__main__":
    unittest.main()
