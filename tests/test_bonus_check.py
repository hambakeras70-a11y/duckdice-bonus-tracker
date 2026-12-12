import unittest

from duckdice_bonus_check import build_summary


class BonusCheckSummaryTests(unittest.TestCase):
    def test_reports_active_bonus_without_interpreting_margin(self):
        summary, active, count = build_summary([
            {"name": "SOL bonus", "status": "active", "symbol": "SOL", "margin": "12.5"}
        ])
        self.assertEqual(active, 1)
        self.assertEqual(count, 1)
        self.assertIn("Exactly one active wagering bonus", summary)
        self.assertIn("API margin (raw)", summary)
        self.assertIn("not interpreted as bonus balance", summary)

    def test_handles_empty_bonus_list(self):
        summary, active, count = build_summary([])
        self.assertEqual((active, count), (0, 0))
        self.assertIn("No active wagering bonus", summary)

    def test_escapes_api_text_for_markdown_table(self):
        summary, active, count = build_summary([
            {"name": "Bonus | injected\ntext", "status": "active", "symbol": "SOL", "margin": "1"}
        ])
        self.assertEqual((active, count), (1, 1))
        self.assertIn("Bonus \\| injected text", summary)
        self.assertNotIn("injected\ntext", summary)


if __name__ == "__main__":
    unittest.main()
