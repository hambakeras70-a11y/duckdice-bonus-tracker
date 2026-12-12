#!/usr/bin/env python3
"""Read-only DuckDice bonus progress calculator; never places bets."""
import argparse
import math


def calculate_progress(target, completed):
    """Return remaining wagering and capped percentage after strict validation."""
    if not math.isfinite(target) or target <= 0:
        raise ValueError("Target harus berupa angka terbatas dan lebih besar dari nol.")
    if not math.isfinite(completed) or completed < 0:
        raise ValueError("Progres harus berupa angka terbatas dan tidak boleh negatif.")
    remaining = max(target - completed, 0.0)
    percent = min(completed / target * 100, 100.0)
    return remaining, percent


def main():
    parser = argparse.ArgumentParser(description="Calculate manually recorded bonus progress.")
    parser.add_argument("--target", type=float, required=True, help="Total wagering target shown by DuckDice")
    parser.add_argument("--completed", type=float, required=True, help="Wagering progress already completed")
    args = parser.parse_args()

    try:
        remaining, percent = calculate_progress(args.target, args.completed)
    except ValueError as exc:
        parser.error(str(exc))

    print(f"Target:    {args.target:g}")
    print(f"Completed: {args.completed:g}")
    print(f"Remaining: {remaining:g}")
    print(f"Progress:  {percent:.2f}%")
    if args.completed >= args.target:
        print("Recorded target reached. Confirm completion in your DuckDice account.")


if __name__ == "__main__":
    main()
