# DuckDice Bonus Tracker

A read-only progress tracker for recording DuckDice bonus wagering progress.

## Safety and scope
- This project does **not** sign in to DuckDice, submit bets, or automate wagering.
- Never put account passwords, API keys, session cookies, or wallet secrets in this repository or GitHub Actions secrets.
- Record progress manually from the DuckDice account dashboard.
- Verify bonus rules and eligibility on DuckDice before making any decisions.

## Run locally
Requires Python 3.10+.

```bash
python tracker.py --target 1000 --completed 0
```

Replace the example values with progress shown in your account. Amounts are informational and must use the same unit.

The script calculates the remaining amount and percentage. It does not interact with DuckDice.

## GitHub
The repository is private. No workflow is configured to place bets or access account credentials.
