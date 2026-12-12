import unittest
from unittest.mock import patch

from duckdice_live import run_session, StopSession, _initial_sol_balance, DuckDiceClient


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.info_calls = 0

    def user_info(self):
        self.info_calls += 1
        return {"wageringBonuses": [{
            "name": "Test bonus", "status": "active",
            "symbol": "SOL", "hash": "test-bonus-hash"
        }], "balances": [{"currency": "SOL", "main": "0.15818817"}]}

    def place_bonus_bet(self, payload):
        self.calls.append(payload)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def bet_response(mode="bonus", won=True):
    return {
        "bet": {"gameMode": mode, "result": won, "symbol": "SOL"},
        "user": {"balance": "0.15800000"}
    }


class InitialBalanceSchemaTests(unittest.TestCase):
    def test_reads_documented_sol_main_balance(self):
        payload = {"balances": [
            {"currency": "BTC", "main": "1.0"},
            {"currency": "SOL", "main": "0.15818817"}
        ]}
        self.assertEqual(str(_initial_sol_balance(payload)), "0.15818817")

    def test_rejects_missing_or_ambiguous_sol_balance(self):
        with self.assertRaisesRegex(StopSession, "unique SOL main balance"):
            _initial_sol_balance({"balances": []})
        with self.assertRaisesRegex(StopSession, "unique SOL main balance"):
            _initial_sol_balance({"balances": [
                {"currency": "SOL", "main": "0.1"},
                {"currency": "SOL", "main": "0.2"}
            ]})

class LiveExecutionBlockTests(unittest.TestCase):
    def test_real_client_cannot_enter_runner_even_with_loss_limit(self):
        client = DuckDiceClient("test-key")
        with self.assertRaisesRegex(StopSession, "separate Bonus Balance"):
            run_session(client, max_rounds=1, max_session_loss="0.01", emit=lambda _: None)

    def test_http_client_rejects_post_before_network_call(self):
        client = DuckDiceClient("test-key")
        with patch("duckdice_live.urlopen") as network:
            with self.assertRaisesRegex(StopSession, "HTTP writes are disabled"):
                client._request("/api/dice/play", method="POST", body={"amount": "0.00002"})
            network.assert_not_called()

    def test_real_duckdice_post_is_disabled(self):
        client = DuckDiceClient("test-key")
        client._request = lambda *args, **kwargs: self.fail("real API POST must not be called")
        with self.assertRaisesRegex(StopSession, "Live wagering is disabled"):
            client.place_bonus_bet({"amount": "0.00002"})


class LiveRunnerIntegrationTests(unittest.TestCase):
    def test_invalid_initial_bonus_stops_cleanly_before_bet(self):
        client = FakeClient([])
        client.user_info = lambda: {
            "wageringBonuses": [],
            "balances": [{"currency": "SOL", "main": "0.15818817"}]
        }
        with self.assertRaisesRegex(StopSession, "Bonus preflight failed"):
            run_session(client, max_rounds=1, max_session_loss="0.01", emit=lambda _: None)
        self.assertEqual(len(client.calls), 0)

    def test_session_uses_bonus_hash_and_sol_payload(self):
        client = FakeClient([bet_response(), bet_response()])
        messages = []
        completed = run_session(client, max_rounds=2, max_session_loss="0.01", emit=messages.append)
        self.assertEqual(completed, 2)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(client.calls[0]["symbol"], "SOL")
        self.assertEqual(client.calls[0]["amount"], "0.00002")
        self.assertEqual(client.calls[0]["userWageringBonusHash"], "test-bonus-hash")

    def test_stops_if_bet_response_omits_currency(self):
        response = bet_response()
        del response["bet"]["symbol"]
        client = FakeClient([response])
        with self.assertRaisesRegex(StopSession, "currency was not SOL"):
            run_session(client, max_rounds=1, max_session_loss="0.01", emit=lambda _: None)
        self.assertEqual(len(client.calls), 1)

    def test_stops_if_response_is_not_bonus_mode(self):
        client = FakeClient([bet_response(mode="main"), bet_response()])
        with self.assertRaisesRegex(StopSession, "not confirmed as bonus"):
            run_session(client, max_rounds=2, max_session_loss="0.01", emit=lambda _: None)
        self.assertEqual(len(client.calls), 1)

    def test_stops_on_ambiguous_post_without_retry(self):
        client = FakeClient([StopSession("uncertain") , bet_response()])
        with self.assertRaisesRegex(StopSession, "uncertain"):
            run_session(client, max_rounds=2, max_session_loss="0.01", emit=lambda _: None)
        self.assertEqual(len(client.calls), 1)

    def test_rejects_loss_limit_above_starting_balance_before_bet(self):
        client = FakeClient([bet_response()])
        with self.assertRaisesRegex(StopSession, "cannot exceed the starting SOL balance"):
            run_session(client, max_rounds=1, max_session_loss="1", emit=lambda _: None)
        self.assertEqual(len(client.calls), 0)
    def test_requires_positive_session_loss_limit(self):
        client = FakeClient([bet_response()])
        with self.assertRaisesRegex(StopSession, "MAX_SESSION_LOSS is required"):
            run_session(client, max_rounds=1, emit=lambda _: None)
        self.assertEqual(len(client.calls), 0)

    def test_stops_after_session_loss_limit_is_reached(self):
        client = FakeClient([
            {"bet": {"gameMode": "bonus", "result": False, "symbol": "SOL"},
             "user": {"balance": "0.14818817"}},
            bet_response()
        ])
        messages = []
        completed = run_session(client, max_rounds=2, max_session_loss="0.01", emit=messages.append)
        self.assertEqual(completed, 1)
        self.assertEqual(len(client.calls), 1)
        self.assertTrue(any("Session loss limit reached" in m for m in messages))
    def test_stops_before_bet_that_exceeds_remaining_loss_allowance(self):
        client = FakeClient([bet_response()])
        messages = []
        completed = run_session(
            client, max_rounds=2, max_session_loss="0.00001", emit=messages.append
        )
        self.assertEqual(completed, 0)
        self.assertEqual(len(client.calls), 0)
        self.assertTrue(any("exceeds remaining session-loss allowance" in m for m in messages))
    def test_rejects_zero_or_excessive_round_count(self):
        client = FakeClient([])
        for count in (0, 1_000_000):
            with self.subTest(count=count):
                with self.assertRaises(StopSession):
                    run_session(client, max_rounds=count, max_session_loss="0.01", emit=lambda _: None)


if __name__ == "__main__":
    unittest.main()
