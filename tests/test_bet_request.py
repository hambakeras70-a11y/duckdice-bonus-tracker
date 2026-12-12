import unittest
from decimal import Decimal

from bet_request import BetRequestError, MAX_SINGLE_BET, build_bonus_bet_payload


class BetPayloadTests(unittest.TestCase):
    def test_builds_payload_for_bonus_without_sending(self):
        payload = build_bonus_bet_payload(
            symbol="SOL", chance=30, is_high=False,
            amount="0.00002", bonus_hash=" bonus-hash "
        )
        self.assertEqual(payload, {
            "symbol": "SOL", "chance": 30.0, "isHigh": False,
            "amount": "0.00002", "userWageringBonusHash": "bonus-hash"
        })

    def test_accepts_progression_chances_and_fallback_chance(self):
        for chance in (30, 40, 50, 60, 70, 80, 90, 98, 65):
            with self.subTest(chance=chance):
                payload = build_bonus_bet_payload(
                    symbol="SOL", chance=chance, is_high=True,
                    amount="0.00002", bonus_hash="hash"
                )
                self.assertEqual(payload["chance"], float(chance))

    def test_rejects_chances_outside_api_range(self):
        for chance in (0, -1, 99, 100, "NaN", "Infinity"):
            with self.subTest(chance=chance):
                with self.assertRaises(BetRequestError):
                    build_bonus_bet_payload(
                        symbol="SOL", chance=chance, is_high=True,
                        amount="0.00002", bonus_hash="hash"
                    )

    def test_accepts_exact_maximum_bet(self):
        payload = build_bonus_bet_payload(
            symbol="SOL", chance=65, is_high=True,
            amount=str(MAX_SINGLE_BET), bonus_hash="hash"
        )
        self.assertEqual(Decimal(payload["amount"]), MAX_SINGLE_BET)

    def test_rejects_amount_above_cap(self):
        with self.assertRaisesRegex(BetRequestError, "exceeds"):
            build_bonus_bet_payload(
                symbol="SOL", chance=65, is_high=True,
                amount="0.01741226", bonus_hash="hash"
            )

    def test_rejects_wrong_currency_or_missing_hash(self):
        cases = [
            {"symbol": "BTC", "chance": 30, "bonus_hash": "hash"},
            {"symbol": "SOL", "chance": 30, "bonus_hash": ""},
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(BetRequestError):
                    build_bonus_bet_payload(
                        is_high=True, amount="0.00002", **case
                    )

    def test_rejects_non_boolean_direction(self):
        with self.assertRaisesRegex(BetRequestError, "boolean"):
            build_bonus_bet_payload(
                symbol="SOL", chance=30, is_high="false",
                amount="0.00002", bonus_hash="hash"
            )


if __name__ == "__main__":
    unittest.main()
