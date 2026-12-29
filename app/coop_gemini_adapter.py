#!/usr/bin/env python3
"""Gemini adapter for Coop structured task briefs. Manual review only; no external sends or payouts."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class CoopGeminiError(RuntimeError):
    pass


DEFAULT_MODEL = os.environ.get("COOP_GEMINI_MODEL", "gemini-2.5-flash")


def generate_gemini_brief(task: str, evidence: list[dict[str, Any]], api_key: str | None = None) -> dict[str, Any]:
    key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise CoopGeminiError("GEMINI_API_KEY is not set in environment.")

    prompt = (
        "Return strict JSON with keys: summary (str), verified_facts (list[str]), "
        "unknowns (list[str]), draft (str), risk_flags (list[str]), next_step (str). "
        "Never claim real payments or external messages were sent.\n"
        f"Task: {task}\n"
        f"Evidence: {json.dumps(evidence)}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{DEFAULT_MODEL}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise CoopGeminiError(f"Gemini HTTP {e.code}; check GEMINI_API_KEY, model access, and billing.") from None
    except Exception as e:
        raise CoopGeminiError(f"Gemini request error: {e}") from None

    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
    except Exception as e:
        raise CoopGeminiError(f"Failed to parse Gemini JSON brief: {e}") from None

    parsed["provider"] = f"gemini:{DEFAULT_MODEL}"
    return parsed


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY_SET= False — export GEMINI_API_KEY first to run live Gemini adapter.")
    else:
        out = generate_gemini_brief(
            "Daily Pay Lane: AI Evaluation, Research & Paid Studies Queue",
            [
                {"source": "platforms", "targets": ["DataAnnotation", "User Interviews", "Outlier", "CloudResearch"]},
                {"source": "payout_policy", "rails": ["Cash App", "PayPal", "eCheck"], "mode": "manual_review_only"},
            ],
        )
        print(json.dumps(out, indent=2))
