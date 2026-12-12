import unittest

from monte_carlo import one_trial


class SequenceRng:
    def __init__(self, values):
        self.values = iter(values)

    def random(self):
        return next(self.values)


class ConstantRng:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class StrategyRuleTests(unittest.TestCase):
    def test_strategy_settings_reset_every_100_rounds(self):
        result = one_trial(SequenceRng([0.99] * 100 + [0.0]), rounds=101, balance=1e100, max_stake=1e100)
        self.assertEqual(result["played"], 101)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)

    def test_two_65_percent_rolls_at_cap_then_resets_strategy(self):
        result = one_trial(ConstantRng(0.99), rounds=4, balance=1.0, max_stake=0.00003)
        self.assertEqual(result["played"], 4)
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)
        self.assertLessEqual(result["peak_stake"], 0.00003)

    def test_fallback_starts_when_progression_reaches_exact_cap(self):
        result = one_trial(ConstantRng(0.99), rounds=3, balance=1.0, max_stake=0.000027)
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)
        self.assertEqual(result["played"], 3)

    def test_fallback_is_not_cut_off_by_100_round_reset(self):
        values = [0.0] * 99 + [0.99, 0.99, 0.99]
        result = one_trial(SequenceRng(values), rounds=102, balance=1.0, max_stake=0.000025)
        self.assertEqual(result["played"], 102)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)

    def test_reports_insufficient_balance_stop_reason(self):
        result = one_trial(ConstantRng(0.99), rounds=1, balance=0.00001)
        self.assertEqual(result["played"], 0)
        self.assertTrue(result["stopped_for_insufficient_balance"])

    def test_stops_before_bet_exceeds_maximum_stake(self):
        result = one_trial(ConstantRng(0.99), rounds=10, balance=1.0, max_stake=0.000025)
        self.assertGreater(result["fallback_sequences"], 0)
        self.assertLessEqual(result["peak_stake"], 0.000025)


    def test_two_fallback_wins_apply_65_percent_payout_and_reset(self):
        result = one_trial(
            SequenceRng([0.99, 0.99, 0.0, 0.0]),
            rounds=4,
            balance=1.0,
            max_stake=0.00003,
        )
        expected = 1.0 - 0.00002 - 0.000027 + 2 * 0.00003 * (99.0 / 65.0 - 1.0)
        self.assertAlmostEqual(result["balance"], expected, places=12)
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)


if __name__ == "__main__":
    unittest.main()
