#!/usr/bin/env python3
"""Read-only DuckDice account/bonus check. This script never places bets."""
import html
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def safe_text(value):
    """Keep API-provided text on one line and escape it for Markdown tables."""
    return html.escape(" ".join(str(value).split()), quote=False).replace("|", "\\|")


def build_summary(bonuses, wagered=None):
    rows = []
    active_count = 0
    for bonus in bonuses:
        if not isinstance(bonus, dict):
            continue
        status = safe_text(bonus.get("status", "unknown"))
        name = safe_text(bonus.get("name", "Unnamed bonus"))
        symbol = safe_text(bonus.get("symbol", "unknown"))
        margin = safe_text(bonus.get("margin", "unknown"))
        if str(bonus.get("status", "")).strip().lower() == "active":
            active_count += 1
        rows.append(f"| {name} | {status} | {symbol} | {margin} |")

    if active_count == 1:
        result = "Exactly one active wagering bonus was found."
    elif active_count == 0:
        result = "No active wagering bonus was identified."
    else:
        result = f"{active_count} active bonuses found; manual review is required."

    table = [
        "| Bonus | Status | Currency | API margin (raw) |",
        "|---|---|---|---|",
        *rows,
    ]

    # The documented user-info 'wagered' values are account-level totals,
    # not bonus-specific wagering progress. Display without deriving progress.
    wagered_rows = []
    if isinstance(wagered, list):
        for item in wagered:
            if isinstance(item, dict) and item.get("currency") is not None and item.get("amount") is not None:
                currency = safe_text(item["currency"])
                amount = safe_text(item["amount"])
                wagered_rows.append(f"| {currency} | {amount} |")
    wagered_section = []
    if wagered_rows:
        wagered_section = [
            "",
            "### Account wagered volume (not bonus-specific)",
            "",
            "| Currency | API amount (raw) |",
            "|---|---|",
            *wagered_rows,
            "",
            "**Note:** These are account-level wagered totals. They are not used to calculate bonus completion or remaining wagering.",
        ]

    return "\n".join([
        "## DuckDice read-only bonus check",
        "",
        result,
        "",
        *table,
        *wagered_section,
        "",
        "**Progress status:** unavailable from the documented user-info fields. The response does not provide bonus-specific completed wagering, remaining wagering, Bonus Balance, or Wagering Coefficient; no completion percentage is estimated.",
        "",
        "**Important:** API margin is shown as returned; it is not interpreted as bonus balance, completed wagering, or remaining wagering.",
        "",
        "Read-only request only. No bets were submitted and no seed was checked or changed.",
    ]), active_count, len(rows)


def extract_account_data(payload):
    """Reject explicit API failures instead of treating them as an empty bonus list."""
    if not isinstance(payload, dict):
        raise ValueError("Unexpected response format.")
    if payload.get("success") is False:
        raise ValueError("DuckDice API reported an unsuccessful response.")
    status = str(payload.get("status", "")).strip().lower()
    if status in {"error", "failed", "failure"}:
        raise ValueError("DuckDice API reported an error status.")
    data = payload.get("data", payload.get("result", payload))
    if not isinstance(data, dict):
        raise ValueError("Account information was not present in the response.")
    if data is payload and payload.get("error"):
        raise ValueError("DuckDice API returned an error without account data.")
    return data


def main():
    api_key = os.environ.get("DUCKDICE_API_KEY", "").strip()
    if not api_key:
        print("ERROR: GitHub Secret DUCKDICE_API_KEY is not configured.")
        return 2

    url = "https://duckdice.io/api/bot/user-info?" + urlencode({"api_key": api_key})
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "duckdice-bonus-readonly-check/1.2"})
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

    try:
        data = extract_account_data(payload)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    bonuses = data.get("wageringBonuses", [])
    if not isinstance(bonuses, list):
        print("ERROR: wageringBonuses was not a list.")
        return 1

    wagered = data.get("wagered", [])
    if not isinstance(wagered, list):
        print("WARNING: wagered field was not a list; omitting account totals.")
        wagered = []

    summary, active_count, record_count = build_summary(bonuses, wagered)
    print("DuckDice API connection: OK")
    print(f"Bonus records returned: {record_count}")
    print(summary)
    print("Safety: this check is read-only. No bets were submitted and no seed was checked or changed.")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as output:
                output.write(summary + "\n")
        except OSError:
            print("WARNING: Could not write the GitHub Actions job summary.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
