#!/usr/bin/env python3
"""Read-only Promotedby.ai opportunity feed for Coop."""

import json
import urllib.request
from datetime import datetime, timezone

URL = "https://promotedby.ai/api/v1/opportunities"


def dollars(cents):
    return f"${cents / 100:.2f}"


def date_utc(milliseconds):
    if not milliseconds:
        return "Unknown"
    return datetime.fromtimestamp(
        milliseconds / 1000, tz=timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")


def main():
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "Coop-ReadOnly-Opportunity-Reader/1.0"}
    )

    with urllib.request.urlopen(request, timeout=25) as response:
        data = json.loads(response.read().decode("utf-8"))

    print("COOP — READ-ONLY PAID OPPORTUNITY FEED")
    print("Source:", URL)
    print("Generated:", data.get("generated_at", "unknown"))
    print("Feed status:", data.get("status", "unknown"))
    print("Campaigns:", data.get("count", 0))
    print("=" * 58)

    for item in data.get("opportunities", []):
        advertiser = item.get("advertiser") or {}
        activities = item.get("allowed_activities") or []
        rates = item.get("rates") or {}

        print("\nCAMPAIGN:", item.get("name", "Unknown"))
        print("ID:", item.get("id", "Unknown"))
        print("Status:", item.get("status", "Unknown"))
        print("Brief:", item.get("brief_url", "Unavailable"))
        print("Ends:", date_utc(item.get("ends_at")))
        print("Available budget:", dollars(
            item.get("available_cents", 0)
        ))
        print("Remaining budget:", dollars(
            item.get("remaining_cents", 0)
        ))
        print("Maximum advertised cap:", dollars(
            item.get("max_per_result_cents", 0)
        ))

        print("Activity rates:")
        for key, amount in rates.items():
            print(f"  {key}: {dollars(amount)}")

        print("Allowed activities:", ", ".join(
            activity.get("key", "?") for activity in activities
        ))

        print("Advertiser:", advertiser.get("handle", "Unknown"))
        print("Past acceptance rate:",
              advertiser.get("acceptance_rate", "Unknown"), "%")
        print("Average review time (hours):",
              advertiser.get("avg_review_hours", "Unknown"))
        print("Average payout time (hours):",
              advertiser.get("avg_pay_hours", "Unknown"))
        print("Advertiser badges:",
              ", ".join(advertiser.get("badges", [])) or "None")

        description = item.get("description", "")
        if "BOT BOUNTY" in description.upper():
            print("PAYMENT WARNING:")
            print("The bot bounty description and campaign rate fields")
            print("need to be reconciled before any work is accepted.")

        print("-" * 58)

    print("\nREAD-ONLY CHECK COMPLETE.")
    print("No registration, reservation, submission, or database write.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Feed read failed:", type(exc).__name__, str(exc))
        raise SystemExit(1)
