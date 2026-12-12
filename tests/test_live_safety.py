import unittest
from decimal import Decimal

from live_safety import LiveSafetyError, validate_live_config


class LiveSafetyConfigTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with self.assertRaises(LiveSafetyError):
            validate_live_config({})

    def test_refuses_live_mode_without_session_loss_limit(self):
        with self.assertRaisesRegex(LiveSafetyError, "MAX_SESSION_LOSS is required"):
            validate_live_config({"ENABLE_LIVE_BETTING": "true"})

    def test_requires_positive_finite_session_loss_limit(self):
        for value in ("0", "-1", "NaN", "Infinity", "abc"):
            with self.subTest(value=value):
                with self.assertRaises(LiveSafetyError):
                    validate_live_config({"ENABLE_LIVE_BETTING": "true", "MAX_SESSION_LOSS": value})

    def test_accepts_explicit_safe_configuration(self):
        config = validate_live_config({
            "ENABLE_LIVE_BETTING": "true",
            "MAX_SESSION_LOSS": "0.01",
            "MAX_ROUNDS": "999999",
        })
        self.assertEqual(config["max_session_loss"], Decimal("0.01"))
        self.assertEqual(config["max_rounds"], 999999)

    def test_rejects_round_limit_outside_hard_cap(self):
        for value in ("0", "1000000", "not-a-number"):
            with self.subTest(value=value):
                with self.assertRaises(LiveSafetyError):
                    validate_live_config({
                        "ENABLE_LIVE_BETTING": "true",
                        "MAX_SESSION_LOSS": "0.01",
                        "MAX_ROUNDS": value,
                    })


if __name__ == "__main__":
    unittest.main()
