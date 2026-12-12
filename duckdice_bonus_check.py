#!/usr/bin/env python3
"""Read-only DuckDice account/bonus check. This script never places bets."""
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

def main():
    api_key = os.environ.get("DUCKDICE_API_KEY", "").strip()
    if not api_key:
        print("ERROR: GitHub Secret DUCKDICE_API_KEY is not configured.")
        return 2

    url = "https://duckdice.io/api/bot/user-info?" + urlencode({"api_key": api_key})
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "duckdice-bonus-readonly-check/1.0"})
    try:
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        print(f"ERROR: DuckDice returned HTTP {exc.code}. Check the API key and account API access.")
        return 1
    except (URLError, TimeoutError):
        print("ERROR: Could not reach DuckDice. Try again later.")
        return 1
    except (ValueError, UnicodeDecodeError):
        print("ERROR: DuckDice returned an unreadable response.")
        return 1

    if not isinstance(payload, dict):
        print("ERROR: Unexpected response format.")
        return 1

    # API responses may wrap account fields in a data/result object.
    data = payload.get("data", payload.get("result", payload))
    if not isinstance(data, dict):
        print("ERROR: Account information was not present in the response.")
        return 1

    bonuses = data.get("wageringBonuses", [])
    if not isinstance(bonuses, list):
        bonuses = []

    print("DuckDice API connection: OK")
    print(f"Bonus records returned: {len(bonuses)}")
    active = []
    for bonus in bonuses:
        if not isinstance(bonus, dict):
            continue
        status = str(bonus.get("status", "unknown"))
        name = str(bonus.get("name", "Unnamed bonus"))
        symbol = str(bonus.get("symbol", "unknown"))
        margin = bonus.get("margin", "unknown")
        print(f"- Name: {name}")
        print(f"  Status: {status}")
        print(f"  Currency: {symbol}")
        print(f"  Margin: {margin}")
        if status.lower() == "active":
            active.append(bonus)

    if len(active) == 1:
        print("Result: exactly one active wagering bonus was found.")
    elif len(active) == 0:
        print("Result: no active wagering bonus was identified.")
    else:
        print(f"Result: {len(active)} active bonuses found; manual review is required.")

    print("Safety: this check is read-only. No bets were submitted and no seed was checked or changed.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
