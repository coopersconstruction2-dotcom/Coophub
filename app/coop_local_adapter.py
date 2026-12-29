#!/usr/bin/env python3
"""Local/offline test adapter matching Coop's structured brief contract. No external or payment actions."""
from __future__ import annotations
import json
from typing import Any


def generate_local_brief(task: str, evidence: list[dict[str, Any]], provider_label: str = "local_sim_v1") -> dict[str, Any]:
    return {
        "provider": provider_label,
        "summary": f"Simulated local evaluation for task: {task}",
        "verified_facts": [
            f"Evidence items supplied: {len(evidence)}",
            "Manual review gate active; no automatic messages or payouts executed",
        ],
        "unknowns": [
            "Live external API key not yet bound in current shell session",
            "Daily customer conversion and cleared payout count pending live checkout run",
        ],
        "draft": (
            f"Daily-pay workflow packet prepared for '{task}'. "
            "Confirm offer price, delivery/access link, and payout rail (Cash App, PayPal, or eCheck) before publishing."
        ),
        "risk_flags": [
            "Keep simulated/test entries separated from verified cleared cash records",
            "Do not treat draft output as a completed sale or settled payout",
        ],
        "next_step": "Verify daily-pay offer terms and test a real provider adapter (OpenAI, Claude, or Gemini) when ready.",
    }


if __name__ == "__main__":
    sample_out = generate_local_brief(
        "Daily Pay AI Automation & Watch Lounge Checkout Workflow",
        [
            {"source": "lounge_status", "settled_net_total": 316.0, "titles_count": 10},
            {"source": "payout_policy", "rails": ["Cash App", "PayPal", "eCheck"], "mode": "manual_review_only"},
        ],
    )
    print(json.dumps(sample_out, indent=2))
