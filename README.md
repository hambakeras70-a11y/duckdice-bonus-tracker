# DuckDice Bonus Tracker

A progress tracker with an optional **read-only** DuckDice API check.

## Safety and scope
- The tracker can calculate manually recorded wagering progress.
- `duckdice_bonus_check.py` calls DuckDice's account-info endpoint to inspect wagering bonus metadata.
- No file or workflow in this repository submits bets or automates wagering.
- Never commit an API key, password, session cookie, or wallet secret.
- Verify bonus rules and eligibility in your DuckDice account.

## Read-only API check
1. In GitHub, open **Settings → Secrets and variables → Actions**.
2. Add a repository secret named `DUCKDICE_API_KEY` with your DuckDice Bot API key. Do not paste it into chat or source files.
3. Open **Actions → Read-only DuckDice bonus check → Run workflow**.
4. Open the completed run to view whether an active wagering bonus was detected. The script does not print the API key.

The check uses DuckDice's `GET /api/bot/user-info` endpoint only. It does not call any betting endpoint.

## Run the manual tracker locally
Requires Python 3.10+.

```bash
python tracker.py --target 1000 --completed 0
```

Replace the example values with progress shown in your account. Amounts are informational and must use the same unit.

## GitHub Pages
The public tracker site is:
https://hambakeras70-a11y.github.io/duckdice-bonus-tracker/
