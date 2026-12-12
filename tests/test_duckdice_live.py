import unittest

from duckdice_live import run_session, StopSession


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
        }]}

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


class LiveRunnerIntegrationTests(unittest.TestCase):
    def test_session_uses_bonus_hash_and_sol_payload(self):
        client = FakeClient([bet_response(), bet_response()])
        messages = []
        completed = run_session(client, max_rounds=2, emit=messages.append)
        self.assertEqual(completed, 2)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(client.calls[0]["symbol"], "SOL")
        self.assertEqual(client.calls[0]["amount"], "0.00002")
        self.assertEqual(client.calls[0]["userWageringBonusHash"], "test-bonus-hash")

    def test_stops_if_response_is_not_bonus_mode(self):
        client = FakeClient([bet_response(mode="main"), bet_response()])
        with self.assertRaisesRegex(StopSession, "not confirmed as bonus"):
            run_session(client, max_rounds=2, emit=lambda _: None)
        self.assertEqual(len(client.calls), 1)

    def test_stops_on_ambiguous_post_without_retry(self):
        client = FakeClient([StopSession("uncertain") , bet_response()])
        with self.assertRaisesRegex(StopSession, "uncertain"):
            run_session(client, max_rounds=2, emit=lambda _: None)
        self.assertEqual(len(client.calls), 1)

    def test_rejects_zero_or_excessive_round_count(self):
        client = FakeClient([])
        for count in (0, 1_000_000):
            with self.subTest(count=count):
                with self.assertRaises(StopSession):
                    run_session(client, max_rounds=count, emit=lambda _: None)


if __name__ == "__main__":
    unittest.main()
