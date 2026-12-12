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

    def test_rejects_zero_target(self):
        result = self.run_tracker("--target", "0", "--completed", "0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--target must be greater than zero", result.stderr)

    def test_rejects_negative_completed(self):
        result = self.run_tracker("--target", "100", "--completed", "-1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--completed cannot be negative", result.stderr)

if __name__ == "__main__":
    unittest.main()
