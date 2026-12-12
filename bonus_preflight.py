"""Pure validation of DuckDice bonus preflight data; no network or wagers."""
from dataclasses import dataclass


class PreflightError(ValueError):
    pass


@dataclass(frozen=True)
class Bonus:
    name: str
    symbol: str
    wagering_hash: str


def extract_active_bonus(payload):
    """Require exactly one active SOL bonus and a usable wagering hash."""
    if not isinstance(payload, dict):
        raise PreflightError("Account response must be an object.")
    if payload.get("success") is False:
        raise PreflightError("Account API reported an unsuccessful response.")
    if str(payload.get("status", "")).strip().lower() in {"error", "failed", "failure"}:
        raise PreflightError("Account API reported an error status.")
    if payload.get("error"):
        raise PreflightError("Account API returned an error.")
    data = payload.get("data", payload.get("result", payload))
    if not isinstance(data, dict):
        raise PreflightError("Account data is missing.")
    if data.get("success") is False:
        raise PreflightError("Account API data reported an unsuccessful response.")
    if str(data.get("status", "")).strip().lower() in {"error", "failed", "failure"}:
        raise PreflightError("Account API data reported an error status.")
    if data.get("error"):
        raise PreflightError("Account API data contains an error.")
    bonuses = data.get("wageringBonuses")
    if not isinstance(bonuses, list):
        raise PreflightError("wageringBonuses is missing or malformed.")

    active = [
        item for item in bonuses
        if isinstance(item, dict) and str(item.get("status", "")).strip().lower() == "active"
    ]
    if len(active) != 1:
        raise PreflightError(f"Expected exactly one active bonus; found {len(active)}.")

    item = active[0]
    symbol = str(item.get("symbol", "")).upper()
    if symbol != "SOL":
        raise PreflightError(f"Active bonus currency must be SOL; received {symbol or 'unknown'}.")

    wagering_hash = item.get("hash")
    if not isinstance(wagering_hash, str) or not wagering_hash.strip():
        raise PreflightError("Active bonus wagering hash is missing.")

    name = str(item.get("name", "Unnamed bonus"))
    return Bonus(name=name, symbol=symbol, wagering_hash=wagering_hash.strip())


def validate_bet_result(payload):
    """Accept only an unambiguous, successful response explicitly marked as bonus mode."""
    if not isinstance(payload, dict):
        raise PreflightError("Bet response is not an object; result is ambiguous.")
    if payload.get("success") is False or payload.get("error"):
        raise PreflightError("Bet API reported an error; do not retry automatically.")
    if str(payload.get("status", "")).strip().lower() in {"error", "failed", "failure"}:
        raise PreflightError("Bet API reported an error status; do not retry automatically.")

    data = payload.get("data", payload.get("result", payload))
    if not isinstance(data, dict):
        raise PreflightError("Bet response data is missing; do not retry automatically.")
    if data.get("success") is False or data.get("error"):
        raise PreflightError("Bet response contains an API error; do not retry automatically.")
    if str(data.get("status", "")).strip().lower() in {"error", "failed", "failure"}:
        raise PreflightError("Bet response contains an API error status; do not retry automatically.")

    bet = data.get("bet", data)
    if not isinstance(bet, dict):
        raise PreflightError("Bet details are missing; do not retry automatically.")
    mode = str(bet.get("gameMode", "")).strip().lower()
    if mode != "bonus":
        raise PreflightError(f"Bet mode is not confirmed as bonus (received {mode or 'unknown'}).")
    return bet
