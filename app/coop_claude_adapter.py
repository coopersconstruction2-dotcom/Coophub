#!/usr/bin/env python3
"""Claude adapter for Coop structured task briefs. Manual review only; no external sends or payouts."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class CoopClaudeError(RuntimeError):
    pass


DEFAULT_MODEL = os.environ.get("COOP_CLAUDE_MODEL", "claude-sonnet-4-5")
ANTHROPIC_VERSION = os.environ.get("COOP_ANTHROPIC_VERSION", "2023-06-01")


def generate_claude_brief(task: str, evidence: list[dict[str, Any]], api_key: str | None = None) -> dict[str, Any]:
    key = (api_key or os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        raise CoopClaudeError("ANTHROPIC_API_KEY is not set in environment.")

    system_prompt = (
        "Return strict JSON only with keys: summary (str), verified_facts (list[str]), "
        "unknowns (list[str]), draft (str), risk_flags (list[str]), next_step (str). "
        "Never claim real payments or external messages were sent."
    )
    user_prompt = f"Task: {task}\nEvidence: {json.dumps(evidence)}"

    payload = {
        "model": DEFAULT_MODEL,
        "max_tokens": 1024,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": ANTHROPIC_VERSION,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise CoopClaudeError(f"Claude HTTP {e.code}; check ANTHROPIC_API_KEY, model access, and billing.") from None
    except Exception as e:
        raise CoopClaudeError(f"Claude request error: {e}") from None

    try:
        text = body["content"][0]["text"].strip()
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(lines[1:-1] if lines[-1].strip().startswith("```") else lines[1:]).strip()
        parsed = json.loads(text)
    except Exception as e:
        raise CoopClaudeError(f"Failed to parse Claude JSON brief: {e}") from None

    parsed["provider"] = f"claude:{DEFAULT_MODEL}"
    return parsed


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY_SET= False — export ANTHROPIC_API_KEY first to run live Claude adapter.")
    else:
        out = generate_claude_brief(
            "Daily Pay Lane: AI Evaluation, Research & Paid Studies Queue",
            [
                {"source": "platforms", "targets": ["DataAnnotation", "User Interviews", "Outlier", "CloudResearch"]},
                {"source": "payout_policy", "rails": ["Cash App", "PayPal", "eCheck"], "mode": "manual_review_only"},
            ],
        )
        print(json.dumps(out, indent=2))
