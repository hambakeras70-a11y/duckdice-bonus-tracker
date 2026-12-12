import unittest

from bonus_preflight import PreflightError, extract_active_bonus, validate_bet_result


class BonusPreflightTests(unittest.TestCase):
    def test_rejects_unsuccessful_account_api_envelopes(self):
        for payload in (
            {"success": False, "data": {"wageringBonuses": []}},
            {"status": "error", "message": "unavailable"},
            {"error": "invalid key"},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(PreflightError):
                    extract_active_bonus(payload)

    def test_rejects_errors_inside_wrapped_account_data(self):
        for payload in (
            {"data": {"success": False, "wageringBonuses": []}},
            {"result": {"status": "failed", "wageringBonuses": []}},
            {"data": {"error": "account unavailable", "wageringBonuses": []}},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(PreflightError):
                    extract_active_bonus(payload)

    def test_trims_bonus_status_whitespace(self):
        result = extract_active_bonus({"wageringBonuses": [
            {"name": "Daily", "status": " active ", "symbol": "SOL", "hash": "abc"}
        ]})
        self.assertEqual(result.wagering_hash, "abc")

    def test_extracts_single_active_sol_bonus(self):
        result = extract_active_bonus({"wageringBonuses": [
            {"name": "Daily", "status": "active", "symbol": "SOL", "hash": "abc"}
        ]})
        self.assertEqual(result.name, "Daily")
        self.assertEqual(result.wagering_hash, "abc")

    def test_rejects_zero_or_multiple_active_bonuses(self):
        for bonuses in ([], [
            {"status": "active", "symbol": "SOL", "hash": "a"},
            {"status": "active", "symbol": "SOL", "hash": "b"},
        ]):
            with self.subTest(bonuses=bonuses):
                with self.assertRaises(PreflightError):
                    extract_active_bonus({"wageringBonuses": bonuses})

    def test_rejects_non_sol_bonus(self):
        with self.assertRaisesRegex(PreflightError, "currency must be SOL"):
            extract_active_bonus({"wageringBonuses": [
                {"status": "active", "symbol": "BTC", "hash": "abc"}
            ]})

    def test_rejects_missing_bonus_hash(self):
        with self.assertRaisesRegex(PreflightError, "hash is missing"):
            extract_active_bonus({"wageringBonuses": [
                {"status": "active", "symbol": "SOL"}
            ]})

    def test_accepts_documented_nested_bonus_response(self):
        payload = {"bet": {
            "hash": "bet-hash", "gameMode": " bonus ", "result": True,
            "symbol": "SOL", "betAmount": "0.00002"
        }, "user": {"balance": "1.0"}}
        bet = validate_bet_result(payload)
        self.assertEqual(bet["hash"], "bet-hash")
        self.assertTrue(bet["result"])

    def test_rejects_api_errors_in_top_level_and_wrapped_responses(self):
        for payload in (
            {"error": "rejected"},
            {"success": False, "bet": {"gameMode": "bonus"}},
            {"data": {"error": "rejected", "bet": {"gameMode": "bonus"}}},
            {"result": {"status": "failed", "bet": {"gameMode": "bonus"}}},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(PreflightError):
                    validate_bet_result(payload)

    def test_accepts_only_explicit_bonus_game_mode(self):
        bet = validate_bet_result({"bet": {"gameMode": "bonus", "id": "x"}})
        self.assertEqual(bet["id"], "x")
        for payload in ({}, {"bet": {"gameMode": "main"}}, {"bet": {}}):
            with self.subTest(payload=payload):
                with self.assertRaises(PreflightError):
                    validate_bet_result(payload)


if __name__ == "__main__":
    unittest.main()
