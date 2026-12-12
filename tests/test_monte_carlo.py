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


class SeedResetRuleTests(unittest.TestCase):
    def test_seed_reset_is_deferred_until_win_after_100_rounds(self):
        rng = SequenceRng([0.99] * 100 + [0.0])
        result = one_trial(rng, rounds=101, balance=1e100, max_stake=1e100)

        self.assertEqual(result["simulated_seed_resets"], 1)
        self.assertFalse(result["seed_reset_still_pending"])
        self.assertEqual(result["played"], 101)

    def test_seed_reset_remains_pending_if_no_win_after_boundary(self):
        result = one_trial(ConstantRng(0.99), rounds=101, balance=1e100, max_stake=1e100)

        self.assertEqual(result["simulated_seed_resets"], 0)
        self.assertTrue(result["seed_reset_still_pending"])
        self.assertGreater(result["deferred_seed_rounds"], 0)
        self.assertEqual(result["played"], 101)

    def test_no_seed_reset_before_100_round_boundary(self):
        result = one_trial(ConstantRng(0.99), rounds=100, balance=1e100, max_stake=1e100)

        self.assertEqual(result["simulated_seed_resets"], 0)
        self.assertFalse(result["seed_reset_still_pending"])

    def test_two_65_percent_rolls_at_cap_then_resets_strategy(self):
        result = one_trial(
            ConstantRng(0.99),
            rounds=4,
            balance=1.0,
            max_stake=0.00003,
        )
        self.assertEqual(result["played"], 4)
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)
        self.assertLessEqual(result["peak_stake"], 0.00003)

    def test_fallback_starts_when_progression_reaches_exact_cap(self):
        result = one_trial(
            ConstantRng(0.99),
            rounds=3,
            balance=1.0,
            max_stake=0.000027,
        )
        self.assertEqual(result["fallback_sequences"], 1)
        self.assertEqual(result["fallback_rolls_remaining"], 0)
        self.assertEqual(result["final_stake"], 0.00002)
        self.assertEqual(result["final_chance"], 30.0)
        self.assertEqual(result["played"], 3)

    def test_stops_before_bet_exceeds_maximum_stake(self):
        result = one_trial(
            ConstantRng(0.99),
            rounds=10,
            balance=1.0,
            max_stake=0.000025,
        )
        self.assertGreater(result["fallback_sequences"], 0)
        self.assertLessEqual(result["peak_stake"], 0.000025)


if __name__ == "__main__":
    unittest.main()
