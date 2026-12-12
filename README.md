# DuckDice Bonus Tracker

This repository contains a progress tracker, read-only bonus inspection, strategy simulation, and a separately gated DuckDice API runner.

## API integration status

**Live wagering is disabled in the code.** The `DuckDiceClient.place_bonus_bet()` method refuses all real POST requests, and the command-line entry point exits safely. The API schema available here does not establish that the ordinary `user.balance` is the correct bonus bankroll for enforcing a session-loss limit. Mocked tests exercise strategy logic only; they do not authorize or perform real wagers. No live GitHub Actions workflow is installed or running.


- `duckdice_bonus_check.py` uses the documented `GET /api/bot/user-info` endpoint to inspect the active wagering bonus.
- `duckdice_live.py` contains the API client for `GET /api/bot/user-info` and `POST /api/dice/play`.
- The live runner code requires `ENABLE_LIVE_BETTING=true`, `DUCKDICE_API_KEY`, and a positive `MAX_SESSION_LOSS`; it checks the remaining loss allowance before each request, stops if the next wager would exceed that allowance, uses the active bonus hash, requires every returned bet to confirm `gameMode=bonus`, limits each wager to 0.01741225 SOL, and never retries an uncertain POST.
- The runner does not call any seed endpoint.
- The live runner has mocked integration tests; those tests do not connect to DuckDice or place wagers.
- **No GitHub Actions live-execution workflow is installed or running.** The existing Actions workflows are tests, simulation, Pages deployment, and read-only bonus inspection. The runner changes are validated only with mocked tests; they do not establish that the DuckDice POST response schema or real-account balance behavior is compatible. No real wagers have been verified.

Never commit an API key, password, session cookie, or wallet secret. Store the API key only in GitHub Actions Secrets as `DUCKDICE_API_KEY`.

## Read-only API check

1. In GitHub, open **Settings → Secrets and variables → Actions**.
2. Add a repository secret named `DUCKDICE_API_KEY` with your DuckDice Bot API key. Do not paste it into chat or source files.
3. Open **Actions → Read-only DuckDice bonus preflight → Run workflow**.
4. Open the completed run to view whether an active wagering bonus was detected.

The check uses `GET /api/bot/user-info` only. It does not place bets or inspect/change seeds.

## Strategy configuration

- Currency: SOL.
- Initial wager: 0.00002 SOL.
- Initial win chance: 30%.
- Maximum single wager: 0.01741225 SOL.
- At the maximum: two rolls at 65%, then reset strategy settings.
- Strategy settings reset every 100 completed rounds; bankroll is not reset.
- No seed reset is used.
- Requested maximum: 999999 rounds. A single GitHub-hosted Actions job has a finite runtime limit, so one run cannot be assumed to finish all 999999 rounds.

The strategy simulation and Monte Carlo model are illustrative only; they are not predictions or guarantees. The per-bet cap is not a total-session-loss limit.

## Tests

Run locally:

```bash
python -m unittest discover -s tests -v
```

## GitHub Pages

https://hambakeras70-a11y.github.io/duckdice-bonus-tracker/
