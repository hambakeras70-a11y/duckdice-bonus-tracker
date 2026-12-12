#!/usr/bin/env python3
"""DuckDice bonus-mode runner scaffold; real wagering is hard-disabled.

Never retries a POST: a timeout or malformed response may mean the bet was accepted.
"""
import json
import os
import sys
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bonus_preflight import extract_active_bonus, validate_bet_result, PreflightError
from bet_request import build_bonus_bet_payload, BetRequestError, MAX_SINGLE_BET
from live_safety import validate_live_config, LiveSafetyError

API = "https://duckdice.io"
INITIAL_STAKE = Decimal("0.00002")
INITIAL_CHANCE = Decimal("30")
MAX_ROUNDS = 999_999
RESET_EVERY = 100


class StopSession(RuntimeError):
    pass


class DuckDiceClient:
    def __init__(self, api_key, timeout=20):
        if not api_key:
            raise StopSession("DUCKDICE_API_KEY is not configured.")
        self.api_key = api_key
        self.timeout = timeout

    def _request(self, path, method="GET", body=None):
        # Defense in depth: this HTTP client is read-only, regardless of caller.
        if method != "GET" or body is not None:
            raise StopSession("HTTP writes are disabled in this client; no request was sent.")
        url = API + path + "?" + urlencode({"api_key": self.api_key})
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(url, data=data, method=method, headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "duckdice-bonus-runner/1.0",
        })
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
        except HTTPError as exc:
            # Never retry a POST; even an error response is logged only by status.
            raise StopSession(f"DuckDice returned HTTP {exc.code}; session stopped, no retry.") from None
        except (URLError, TimeoutError, OSError):
            if method == "POST":
                raise StopSession("Bet request outcome is uncertain; stopped and will NOT retry.") from None
            raise StopSession("Could not read account information; session stopped.") from None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            if method == "POST":
                raise StopSession("Bet response is unreadable; outcome uncertain, no retry.") from None
            raise StopSession("Account response is unreadable.") from None
        if not isinstance(parsed, dict) or parsed.get("error"):
            raise StopSession("DuckDice API returned an error or unexpected response.")
        return parsed

    def user_info(self):
        return self._request("/api/bot/user-info")

    def place_bonus_bet(self, payload):
        """Block real-money POSTs until bonus balance and loss accounting are verified."""
        raise StopSession(
            "Live wagering is disabled: bonus-balance tracking and loss accounting "
            "have not been verified against a supported DuckDice test environment."
        )


def _decimal(value, label):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError):
        raise StopSession(f"Missing or invalid {label}; session stopped.") from None
    if not number.is_finite():
        raise StopSession(f"Invalid {label}; session stopped.")
    return number


def _unwrap(payload):
    data = payload.get("data", payload.get("result", payload))
    if not isinstance(data, dict):
        raise StopSession("Unexpected API response shape.")
    return data


def _initial_sol_balance(payload):
    """Read the documented SOL main balance from user-info, failing closed."""
    data = _unwrap(payload)
    # DuckDice user-info documents balances as an array of currency entries.
    balances = data.get("balances")
    if isinstance(balances, list):
        matches = [
            item for item in balances
            if isinstance(item, dict) and str(item.get("currency", "")).upper() == "SOL"
        ]
        if len(matches) != 1 or matches[0].get("main") is None:
            raise StopSession("A unique SOL main balance is required in user-info; stopped before betting.")
        return _decimal(matches[0]["main"], "initial SOL main balance")
    # Backward-compatible shape only when the API explicitly returns user.balance.
    user = data.get("user")
    if isinstance(user, dict) and user.get("balance") is not None:
        return _decimal(user["balance"], "initial SOL balance")
    raise StopSession("Initial SOL balance is missing from user-info; stopped before betting.")

def _active_bonus(client):
    try:
        return extract_active_bonus(client.user_info())
    except PreflightError as exc:
        raise StopSession(f"Bonus preflight failed: {exc}") from None


def run_session(client, max_rounds=MAX_ROUNDS, max_session_loss=None, emit=print):
    # The public API documents main balance, not the separate Bonus Balance.
    # Never run a real API client until bonus-specific balance accounting is verified.
    if isinstance(client, DuckDiceClient):
        raise StopSession(
            "Live wagering is disabled: DuckDice exposes a separate Bonus Balance, "
            "but this client has no verified read-only field for it."
        )
    if not 1 <= int(max_rounds) <= MAX_ROUNDS:
        raise StopSession(f"MAX_ROUNDS must be 1..{MAX_ROUNDS}.")
    if max_session_loss is None:
        raise StopSession("MAX_SESSION_LOSS is required; live session refused without a loss limit.")
    loss_limit = _decimal(max_session_loss, "MAX_SESSION_LOSS")
    if loss_limit <= 0:
        raise StopSession("MAX_SESSION_LOSS must be positive.")
    account = client.user_info()
    try:
        bonus = extract_active_bonus(account)
    except PreflightError as exc:
        raise StopSession(f"Bonus preflight failed: {exc}") from None
    starting_balance = _initial_sol_balance(account)
    if starting_balance <= 0:
        raise StopSession("Initial SOL balance must be positive; stopped before betting.")
    if loss_limit > starting_balance:
        raise StopSession("MAX_SESSION_LOSS cannot exceed the starting SOL balance.")
    balance = starting_balance
    stake, chance, side = INITIAL_STAKE, INITIAL_CHANCE, False  # UNDER
    loss_streak = 0
    bets_since_switch = 0
    fallback_left = 0
    completed = 0
    next_reset_round = RESET_EVERY

    emit("LIVE MODE: confirmed by workflow input. Currency SOL; bonus mode only.")
    emit(f"Active bonus: {bonus.name}; maximum single bet {MAX_SINGLE_BET} SOL.")
    emit(f"Session loss limit: {loss_limit} SOL from starting balance {starting_balance} SOL.")
    emit("No seed endpoint is used. A POST is never automatically retried.")

    while completed < int(max_rounds):
        net_loss = starting_balance - balance
        remaining_loss = loss_limit - net_loss
        if remaining_loss <= 0:
            emit(f"Session loss limit reached: net loss {net_loss} SOL; stopped before next bet.")
            break
        # Defer a 100-round reset until both mandatory fallback rolls finish.
        if completed >= next_reset_round and fallback_left == 0:
            stake, chance, side = INITIAL_STAKE, INITIAL_CHANCE, False
            loss_streak = 0
            bets_since_switch = 0
            bonus = _active_bonus(client)
            emit(f"Round {completed}: strategy reset; bankroll preserved; bonus rechecked.")
            while next_reset_round <= completed:
                next_reset_round += RESET_EVERY

        if fallback_left == 0 and stake >= MAX_SINGLE_BET:
            stake, chance, fallback_left = MAX_SINGLE_BET, Decimal("65"), 2
            emit("Maximum stake reached: switching to exactly two 65% rolls.")

        if stake > remaining_loss:
            emit(
                f"Next wager {stake} SOL exceeds remaining session-loss allowance "
                f"{remaining_loss} SOL; stopped before sending bet."
            )
            break

        payload = build_bonus_bet_payload(
            symbol="SOL", chance=chance, is_high=side,
            amount=stake, bonus_hash=bonus.wagering_hash,
        )
        response = client.place_bonus_bet(payload)
        try:
            bet = validate_bet_result(response)
        except PreflightError as exc:
            raise StopSession(f"Bet result not confirmed as bonus; stop, no retry: {exc}") from None

        if not isinstance(bet.get("result"), bool):
            raise StopSession("Bet response has no explicit win/loss result; no retry.")
        user = _unwrap(response).get("user")
        if not isinstance(user, dict) or user.get("balance") is None:
            raise StopSession("Bet response has no confirmed balance; stop, no retry.")
        balance = _decimal(user["balance"], "balance")
        if str(bet.get("symbol", "")).upper() != "SOL":
            raise StopSession("Bet response currency was not SOL; stopped.")
        completed += 1
        won = bet["result"]
        emit(
            f"Round {completed}: {'WIN' if won else 'LOSS'} | "
            f"bet={stake} SOL | chance={chance}% | "
            f"side={'OVER' if side else 'UNDER'} | balance={balance} SOL"
        )

        if starting_balance - balance >= loss_limit:
            emit(f"Session loss limit reached: net loss {starting_balance - balance} SOL; stopped before next bet.")
            break

        if balance <= 0:
            emit("Balance is zero; session stopped.")
            break

        if fallback_left:
            fallback_left -= 1
            if fallback_left == 0:
                stake, chance, side = INITIAL_STAKE, INITIAL_CHANCE, False
                loss_streak = 0
                bets_since_switch = 0
                emit("Two fallback rolls completed; strategy reset to initial settings.")
            continue

        if won:
            stake, chance = INITIAL_STAKE, INITIAL_CHANCE
            loss_streak = 0
            side = not side
        else:
            loss_streak += 1
            chance = min(Decimal("98"), chance + Decimal("10"))
            stake *= Decimal("1.35")
            milestone = {2: "1.40", 3: "1.50", 4: "1.60", 5: "1.70"}
            if loss_streak in milestone:
                stake *= Decimal(milestone[loss_streak])

        bets_since_switch += 1
        if bets_since_switch == 3:
            side = not side
            bets_since_switch = 0

        if stake > MAX_SINGLE_BET:
            stake = MAX_SINGLE_BET

    emit(f"Session ended after {completed} confirmed rounds.")
    return completed


def main():
    print("STOP: live wagering is disabled pending verified bonus-balance tracking and loss accounting.")
    return 2

if __name__ == "__main__":
    sys.exit(main())
