import unittest

from duckdice_bonus_check import build_summary, extract_account_data


class BonusCheckSummaryTests(unittest.TestCase):
    def test_rejects_explicit_api_failure(self):
        with self.assertRaisesRegex(ValueError, "unsuccessful response"):
            extract_account_data({"success": False, "data": {}})
        with self.assertRaisesRegex(ValueError, "error status"):
            extract_account_data({"status": "error", "message": "temporarily unavailable"})

    def test_extracts_supported_response_envelopes(self):
        self.assertEqual(extract_account_data({"data": {"wageringBonuses": []}}), {"wageringBonuses": []})
        self.assertEqual(extract_account_data({"result": {"wagered": []}}), {"wagered": []})

    def test_reports_active_bonus_without_interpreting_margin(self):
        summary, active, count = build_summary([
            {"name": "SOL bonus", "status": "active", "symbol": "SOL", "margin": "12.5"}
        ])
        self.assertEqual(active, 1)
        self.assertEqual(count, 1)
        self.assertIn("Exactly one active wagering bonus", summary)
        self.assertIn("API margin (raw)", summary)
        self.assertIn("not interpreted as bonus balance", summary)
        self.assertIn("Progress status:** unavailable", summary)
        self.assertIn("no completion percentage is estimated", summary)

    def test_trims_whitespace_when_counting_active_bonus(self):
        summary, active, count = build_summary([
            {"name": "SOL bonus", "status": " ACTIVE  ", "symbol": "SOL", "margin": "0"}
        ])
        self.assertEqual((active, count), (1, 1))
        self.assertIn("Exactly one active wagering bonus", summary)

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

    def test_shows_account_wagered_without_calling_it_bonus_progress(self):
        summary, active, count = build_summary(
            [{"name": "SOL bonus", "status": "active", "symbol": "SOL", "margin": "0"}],
            [{"currency": "SOL", "amount": "1.234"}],
        )
        self.assertIn("Account wagered volume (not bonus-specific)", summary)
        self.assertIn("| SOL | 1.234 |", summary)
        self.assertIn("not used to calculate bonus completion", summary)
        self.assertEqual((active, count), (1, 1))

    def test_omits_malformed_wagered_rows(self):
        summary, _, _ = build_summary([], [{"currency": "SOL"}, None, "bad"])
        self.assertNotIn("Account wagered volume", summary)


if __name__ == "__main__":
    unittest.main()
