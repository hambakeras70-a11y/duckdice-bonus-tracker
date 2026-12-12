#!/usr/bin/env python3
"""Read-only DuckDice bonus progress calculator; never places bets."""
import argparse

def main():
    parser = argparse.ArgumentParser(description="Calculate manually recorded bonus progress.")
    parser.add_argument("--target", type=float, required=True, help="Total wagering target shown by DuckDice")
    parser.add_argument("--completed", type=float, required=True, help="Wagering progress already completed")
    args = parser.parse_args()

    if args.target <= 0:
        parser.error("--target must be greater than zero")
    if args.completed < 0:
        parser.error("--completed cannot be negative")

    remaining = max(args.target - args.completed, 0)
    percent = min(args.completed / args.target * 100, 100)
    print(f"Target:    {args.target:g}")
    print(f"Completed: {args.completed:g}")
    print(f"Remaining: {remaining:g}")
    print(f"Progress:  {percent:.2f}%")
    if args.completed >= args.target:
        print("Recorded target reached. Confirm completion in your DuckDice account.")

if __name__ == "__main__":
    main()
