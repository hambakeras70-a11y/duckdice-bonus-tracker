#!/usr/bin/env python3
"""Monte Carlo model of the requested DuckDice strategy. Simulation only.

No network calls, API keys, account access, seed changes, or real wagers.
"""
import os
import random
import statistics

INITIAL_BALANCE = float(os.getenv("INITIAL_BALANCE", "0.15818817"))
INITIAL_STAKE = float(os.getenv("INITIAL_STAKE", "0.00002"))
INITIAL_CHANCE = float(os.getenv("INITIAL_CHANCE", "30"))
MAX_STAKE = float(os.getenv("MAX_STAKE", "0.01741225"))
ROUNDS = int(os.getenv("SIM_ROUNDS", "250"))
TRIALS = int(os.getenv("SIM_TRIALS", "10000"))
RESET_EVERY = 100
HOUSE_RETURN = 99.0  # 1% house edge assumption; gross multiplier = 99 / chance


def one_trial(rng, rounds=ROUNDS, balance=INITIAL_BALANCE, max_stake=MAX_STAKE):
    bankroll = balance
    stake = INITIAL_STAKE
    chance = INITIAL_CHANCE
    loss_streak = 0
    side = "UNDER"
    bets_since_switch = 0
    played = 0
    peak_stake = 0.0
    seed_reset_pending = False
    simulated_seed_resets = 0
    deferred_seed_rounds = 0
    stopped_by_max_stake = False
    fallback_rolls_remaining = 0
    fallback_sequences = 0

    for round_no in range(1, rounds + 1):
        # At each 100-round boundary, request a seed reset. If the current
        # session has not recorded a win, defer that seed reset until a win.
        if round_no > 1 and (round_no - 1) % RESET_EVERY == 0:
            seed_reset_pending = True
            # Strategy counters/settings still reset on schedule; bankroll stays.
            stake = INITIAL_STAKE
            chance = INITIAL_CHANCE
            loss_streak = 0
            side = "UNDER"
            bets_since_switch = 0
            fallback_rolls_remaining = 0

        if seed_reset_pending:
            deferred_seed_rounds += 1

        if fallback_rolls_remaining == 0 and stake >= max_stake:
            stake = max_stake
            chance = 65.0
            fallback_rolls_remaining = 2
            fallback_sequences += 1
        if stake > bankroll:
            break

        peak_stake = max(peak_stake, stake)
        played += 1
        in_fallback = fallback_rolls_remaining > 0
        won = rng.random() < (chance / 100.0)
        bankroll -= stake

        if in_fallback:
            if won:
                bankroll += stake * (HOUSE_RETURN / chance)
                if seed_reset_pending:
                    simulated_seed_resets += 1
                    seed_reset_pending = False
            fallback_rolls_remaining -= 1
            if fallback_rolls_remaining == 0:
                stake = INITIAL_STAKE
                chance = INITIAL_CHANCE
                loss_streak = 0
                side = "UNDER"
                bets_since_switch = 0
        elif won:
            bankroll += stake * (HOUSE_RETURN / chance)
            stake = INITIAL_STAKE
            chance = INITIAL_CHANCE
            loss_streak = 0
            side = "OVER" if side == "UNDER" else "UNDER"
            if seed_reset_pending:
                simulated_seed_resets += 1
                seed_reset_pending = False
        else:
            loss_streak += 1
            chance = min(98.0, chance + 10.0)
            stake *= 1.35
            # Extra one-time increases at the stated consecutive-loss milestones.
            milestone_increases = {2: 1.40, 3: 1.50, 4: 1.60, 5: 1.70}
            if loss_streak in milestone_increases:
                stake *= milestone_increases[loss_streak]
            if fallback_rolls_remaining == 0 and stake >= max_stake:
                stake = max_stake
                chance = 65.0
                fallback_rolls_remaining = 2
                fallback_sequences += 1

        if not in_fallback:
            bets_since_switch += 1
        if bets_since_switch == 3:
            side = "OVER" if side == "UNDER" else "UNDER"
            bets_since_switch = 0

    return {
        "balance": bankroll,
        "played": played,
        "broke": played < rounds,
        "peak_stake": peak_stake,
        "simulated_seed_resets": simulated_seed_resets,
        "deferred_seed_rounds": deferred_seed_rounds,
        "seed_reset_still_pending": seed_reset_pending,
        "stopped_by_max_stake": stopped_by_max_stake,
        "fallback_sequences": fallback_sequences,
        "fallback_rolls_remaining": fallback_rolls_remaining,
        "final_stake": stake,
        "final_chance": chance,
    }


def percentile(values, pct):
    ordered = sorted(values)
    index = round((len(ordered) - 1) * pct / 100)
    return ordered[index]


def main():
    if INITIAL_BALANCE <= 0 or INITIAL_STAKE <= 0 or MAX_STAKE <= 0:
        raise SystemExit("INITIAL_BALANCE, INITIAL_STAKE, and MAX_STAKE must be positive")
    if INITIAL_STAKE > MAX_STAKE:
        raise SystemExit("INITIAL_STAKE cannot exceed MAX_STAKE")
    if not 0 < INITIAL_CHANCE < 99:
        raise SystemExit("INITIAL_CHANCE must be between 0 and 99")
    if ROUNDS < 1 or TRIALS < 1:
        raise SystemExit("SIM_ROUNDS and SIM_TRIALS must be positive")

    rng = random.Random(int(os.getenv("SIM_SEED", "20261212")))
    results = [one_trial(rng) for _ in range(TRIALS)]
    balances = [r["balance"] for r in results]
    gains = sum(b > INITIAL_BALANCE for b in balances)
    losses = sum(b < INITIAL_BALANCE for b in balances)
    unchanged = TRIALS - gains - losses
    bankrupt = sum(r["broke"] and not r["stopped_by_max_stake"] for r in results)
    max_stake_stops = sum(r["stopped_by_max_stake"] for r in results)
    fallback_sequences = sum(r["fallback_sequences"] for r in results)
    total_seed_resets = sum(r["simulated_seed_resets"] for r in results)
    total_deferred = sum(r["deferred_seed_rounds"] for r in results)
    pending_at_end = sum(r["seed_reset_still_pending"] for r in results)

    print("MODE: MONTE CARLO SIMULATION ONLY — NO REAL BETS")
    print(f"Starting balance: {INITIAL_BALANCE:.8f} SOL")
    print(f"Starting stake: {INITIAL_STAKE:.8f} SOL")
    print(f"Maximum permitted single bet: {MAX_STAKE:.8f} SOL")
    print("At cap: two bets at 65% chance, then reset strategy to initial settings.")
    print(f"Fallback sequences across all trials: {fallback_sequences:,}")
    print(f"Trials: {TRIALS:,} | Rounds per trial: {ROUNDS}")
    print(f"Strategy settings reset: every {RESET_EVERY} rounds (bankroll preserved)")
    print("Seed reset rule: at 100-round boundary, defer if no win; reset only after next win.")
    print(f"Simulated seed resets across all trials: {total_seed_resets:,}")
    print(f"Deferred-seed rounds across all trials: {total_deferred:,}")
    print(f"Trials ending with seed reset still pending: {pending_at_end:,}")
    print("Assumptions: 30% initial chance; +10 percentage points after each loss;")
    print("stake +35% after a loss, with extra multipliers at loss streaks 2–5;")
    print("win resets stake/chance; gross payout = 99 / chance (1% house edge).")
    print("UNDER/OVER switching is tracked but does not change modeled odds.")
    print()
    print(f"Average ending balance: {statistics.mean(balances):.8f} SOL")
    print(f"Median ending balance:  {statistics.median(balances):.8f} SOL")
    print(f"5th percentile:         {percentile(balances, 5):.8f} SOL")
    print(f"95th percentile:        {percentile(balances, 95):.8f} SOL")
    print(f"Best ending balance:    {max(balances):.8f} SOL")
    print(f"Worst ending balance:   {min(balances):.8f} SOL")
    print(f"Trials ending higher:   {gains:,} ({gains / TRIALS:.2%})")
    print(f"Trials ending lower:    {losses:,} ({losses / TRIALS:.2%})")
    print(f"Trials unchanged:       {unchanged:,}")
    print(f"Stopped by maximum bet limit: {max_stake_stops:,} ({max_stake_stops / TRIALS:.2%})")
    print(f"Stopped early (stake > balance): {bankrupt:,} ({bankrupt / TRIALS:.2%})")
    print(f"Average rounds played:  {statistics.mean(r['played'] for r in results):.1f}")
    print(f"Largest stake observed: {max(r['peak_stake'] for r in results):.8f} SOL")
    print()
    print("Note: this is a mathematical scenario model, not a prediction or guarantee.")
    print("Seed reset events are simulated only; no real DuckDice seed is changed.")


if __name__ == "__main__":
    main()
