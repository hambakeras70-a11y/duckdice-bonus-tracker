"""Fail-closed configuration checks for any future live wagering runner.

This module does not make network requests or place bets.
"""
import os
from decimal import Decimal, InvalidOperation

MAX_ALLOWED_ROUNDS = 999_999


class LiveSafetyError(ValueError):
    pass


def validate_live_config(env=None):
    """Return validated live settings, or fail closed.

    Live execution is disabled unless explicitly enabled. A positive,
    user-chosen session-loss limit is mandatory; there is no implicit default.
    """
    env = os.environ if env is None else env
    enabled = str(env.get("ENABLE_LIVE_BETTING", "")).strip().lower()
    if enabled not in {"true", "1", "yes"}:
        raise LiveSafetyError("Live betting is disabled. Set ENABLE_LIVE_BETTING=true explicitly.")

    raw_loss = str(env.get("MAX_SESSION_LOSS", "")).strip()
    if not raw_loss:
        raise LiveSafetyError("MAX_SESSION_LOSS is required; no default loss limit is assumed.")
    try:
        max_loss = Decimal(raw_loss)
    except InvalidOperation as exc:
        raise LiveSafetyError("MAX_SESSION_LOSS must be a positive decimal amount.") from exc
    if not max_loss.is_finite() or max_loss <= 0:
        raise LiveSafetyError("MAX_SESSION_LOSS must be a finite positive amount.")

    raw_rounds = str(env.get("MAX_ROUNDS", "999999")).strip()
    try:
        rounds = int(raw_rounds)
    except ValueError as exc:
        raise LiveSafetyError("MAX_ROUNDS must be an integer.") from exc
    if rounds < 1 or rounds > MAX_ALLOWED_ROUNDS:
        raise LiveSafetyError(f"MAX_ROUNDS must be between 1 and {MAX_ALLOWED_ROUNDS}.")

    return {"enabled": True, "max_session_loss": max_loss, "max_rounds": rounds}
