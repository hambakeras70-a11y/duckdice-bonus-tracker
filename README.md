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

The check uses DuckDice's `GET /api/bot/user-info` endpoint and performs a read-only compatibility probe of the legacy `GET /api/randomize` seed-status endpoint. The latter was observed in an older third-party bot implementation and is not listed in the current official Bot API documentation. The workflow never calls `POST /api/randomize`, never changes a seed, and does not call any betting endpoint.

## Run the manual tracker locally
Requires Python 3.10+.

```bash
python tracker.py --target 1000 --completed 0
```

Replace the example values with progress shown in your account. Amounts are informational and must use the same unit.

## GitHub Pages
The public tracker site is:
https://hambakeras70-a11y.github.io/duckdice-bonus-tracker/


## Strategy simulation (simulation only)
The `monte_carlo.py` script runs bankroll scenarios and does not connect to DuckDice, change account seeds, or place bets.

Run locally:

```bash
INITIAL_BALANCE=0.15818817 INITIAL_STAKE=0.00002 SIM_ROUNDS=250 SIM_TRIALS=10000 python monte_carlo.py
```

The model uses an assumed 1% house edge and the configured win/loss progression. Results are illustrative, not predictions or guarantees. The model currently defers its **simulated** seed-reset event when a 100-round boundary is reached until the next simulated win. Strategy settings reset at the 100-round boundary; the balance is preserved. This does not change the actual DuckDice Game Seed.

Unit tests for the deferred-reset rule run with:

```bash
python -m unittest discover -s tests -v
```


## Maximum single-bet limit
The strategy simulation is configured with a maximum single wager of **0.01741225 SOL**. It stops before submitting a simulated wager that would exceed this limit. This is a per-bet cap, not a total-loss limit, and it does not prevent losses from accumulating across multiple bets. The cap is currently enforced in the simulator only; no live betting code is enabled.

## Fallback at the maximum bet
When the next progression reaches or would exceed 0.01741225 SOL, the simulation caps the stake at that maximum, switches win chance to 65% before the next roll, performs exactly two rolls at the cap, then resets the strategy settings to the initial 0.00002 SOL stake and 30% chance. This is a simulated rule only; it is not connected to live betting.
