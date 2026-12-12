"""Pure DuckDice bonus bet request validation/building.

This module never performs HTTP requests or submits wagers.
"""
from decimal import Decimal, InvalidOperation

MAX_SINGLE_BET = Decimal("0.01741225")
MIN_CHANCE_EXCLUSIVE = Decimal("0")
MAX_CHANCE_EXCLUSIVE = Decimal("99")


class BetRequestError(ValueError):
    pass


def build_bonus_bet_payload(*, symbol, chance, is_high, amount, bonus_hash):
    """Build a validated API payload without sending it anywhere."""
    if str(symbol).upper() != "SOL":
        raise BetRequestError("Only SOL wagers are permitted by this project configuration.")
    try:
        stake = Decimal(str(amount))
        win_chance = Decimal(str(chance))
    except (InvalidOperation, TypeError) as exc:
        raise BetRequestError("Amount and chance must be valid decimal numbers.") from exc

    if not stake.is_finite() or stake <= 0:
        raise BetRequestError("Bet amount must be finite and greater than zero.")
    if stake > MAX_SINGLE_BET:
        raise BetRequestError(f"Bet amount exceeds the {MAX_SINGLE_BET} SOL single-bet cap.")
    if (not win_chance.is_finite()
            or not MIN_CHANCE_EXCLUSIVE < win_chance < MAX_CHANCE_EXCLUSIVE):
        raise BetRequestError("Win chance must be greater than 0 and less than 99.")
    if not isinstance(is_high, bool):
        raise BetRequestError("is_high must be a boolean.")
    if not isinstance(bonus_hash, str) or not bonus_hash.strip():
        raise BetRequestError("An active bonus hash is required.")

    return {
        "symbol": "SOL",
        "chance": format(win_chance, "f"),
        "isHigh": is_high,
        "amount": format(stake, "f"),
        "userWageringBonusHash": bonus_hash.strip(),
    }
