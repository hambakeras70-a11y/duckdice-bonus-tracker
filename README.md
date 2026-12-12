# DuckDice Bonus Tracker

This repository contains a progress tracker, read-only bonus inspection, strategy simulation, and a separately gated DuckDice API runner.

## API integration status

**Live wagering is disabled in the code.** The `DuckDiceClient.place_bonus_bet()` method refuses all real POST requests, and the command-line entry point exits safely. DuckDice's Help Center explicitly says the Deposit Bonus Balance is designated and separate from game balances, and that Bonus-mode wagering does not update the real game balance. The Bot API documents only ordinary `user.balance` and `balances.main`, not a bonus-specific balance. Those ordinary balance fields therefore cannot enforce a bonus-session loss limit. Mocked tests exercise strategy logic only; they do not authorize or perform real wagers. No live GitHub Actions workflow is installed or running.

- `duckdice_bonus_check.py` uses the documented `GET /api/bot/user-info` endpoint to inspect the active wagering bonus.
- `duckdice_live.py` contains a read-only account client and a runner scaffold; its real wager POST method is deliberately blocked.
- The strategy scaffold includes validation logic for a positive `MAX_SESSION_LOSS`, the active bonus hash, bonus-mode response checks, a 0.01741225 SOL per-bet cap, and no-retry handling; however, it cannot send real wager POSTs while the execution block remains in place.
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

### Bonus progress limitation

The documented `GET /api/bot/user-info` response exposes the active bonus name, status, currency, hash, and `margin`, plus account-wide `wagered` totals grouped by currency. The documented `GET /api/bot/stats/{SYMBOL}` response exposes currency statistics and `balances.main`; it does not document a Bonus Balance field. The `POST /api/dice/play` response documents a bet record (including `gameMode`, result, and bet amount) and ordinary `user.balance`, but not a bonus-specific balance or completed/remaining bonus wagering. The Help Center confirms Bonus Balance is separate and Bonus-mode wagering does not update the real game balance. Therefore:

- The account-wide SOL wagered total must not be presented as progress for this particular bonus.
- The API's `margin` field must not be treated as the Bonus Balance.
- A reliable remaining-progress calculation cannot be made from the documented fields alone. DuckDice's Help Center describes Wagering Progress as Wagering Coefficient × Bonus Balance and states that only Bonus Balance funds count.

Until DuckDice documents or confirms a supported read-only source for those missing values, this project reports the available fields without inventing a completion percentage.

References:
- [DuckDice Bot API — User info and Wagering Bonus fields](https://duckdice.io/bot-api)
- [DuckDice Help Center — Deposit Bonus terminology and wagering rules](https://help.duckdice.io/deposit-bonus/)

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
