#!/usr/bin/env python3
"""Safe dry-run of the requested DuckDice strategy schedule.

This file NEVER calls DuckDice, changes seeds, or places bets.
"""
import os

INITIAL_AMOUNT = "0.00002"
TOTAL_ROUNDS = 999_999
RESET_EVERY = 100
DRY_RUN_STEPS = int(os.getenv("DRY_RUN_STEPS", "250"))


def main() -> int:
    if DRY_RUN_STEPS < 1:
        raise SystemExit("DRY_RUN_STEPS must be at least 1")

    session_round = 0
    completed = 0
    print("MODE: DRY RUN ONLY — NO API CALLS, NO BETS")
    print(f"Initial amount: {INITIAL_AMOUNT} SOL")
    print(f"Configured total rounds: {TOTAL_ROUNDS}")
    print(f"Reset interval: {RESET_EVERY} rounds")
    print(f"Dry-run steps this test: {DRY_RUN_STEPS}")

    while completed < min(DRY_RUN_STEPS, TOTAL_ROUNDS):
        session_round += 1
        completed += 1
        if session_round == RESET_EVERY:
            print(f"Checkpoint at total round {completed}: strategy settings reset")
            session_round = 0

    print(f"Dry-run completed: {completed} rounds")
    print(f"Final session counter: {session_round}")
    print("Safety: no DuckDice connection, no seed changes, no bets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
