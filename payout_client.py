import json
import os
import urllib.error
import urllib.request

HUB_URL = os.environ.get("COOP_PAYOUT_HUB_URL", "http://127.0.0.1:8790").rstrip("/")
HUB_TOKEN = os.environ.get("COOP_PAYOUT_HUB_TOKEN", "").strip()

ALLOWED_REVENUE_TYPES = ("commission", "referral_fee", "affiliate", "advertising")
BAD_REFS = ("", "test", "mock", "placeholder", "todo", "none", "null", "na", "n/a")


def _validate_ref(ref: str) -> str:
    cleaned = (ref or "").strip()
    if cleaned.lower() in BAD_REFS or cleaned.startswith("<"):
        raise ValueError("Real verification_ref is required; placeholders and test refs are blocked.")
    return cleaned


def _post(path: str, payload: dict) -> dict:
    headers = {"Content-Type": "application/json"}
    if HUB_TOKEN:
        headers["Authorization"] = f"Bearer {HUB_TOKEN}"
    req = urllib.request.Request(
        f"{HUB_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Payout hub HTTP {exc.code} on {path}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Payout hub unreachable at {HUB_URL}{path}: {exc.reason}") from exc


def report_verified_payout(
    *,
    source_channel: str,
    revenue_type: str,
    amount_cents: int,
    payment_method: str,
    verification_ref: str,
    superbuddy71_split: float = 0.50,
    notes: str = "",
) -> dict:
    if revenue_type not in ALLOWED_REVENUE_TYPES:
        raise ValueError(f"Invalid revenue_type {revenue_type!r}; allowed: {ALLOWED_REVENUE_TYPES}")
    if int(amount_cents) <= 0:
        raise ValueError("amount_cents must be positive")
    ref = _validate_ref(verification_ref)
    return _post(
        "/api/payout",
        {
            "source_channel": source_channel.strip(),
            "revenue_type": revenue_type,
            "amount_cents": int(amount_cents),
            "payment_method": payment_method.strip(),
            "verification_ref": ref,
            "superbuddy71_split": float(superbuddy71_split),
            "notes": notes.strip(),
        },
    )


def settle_ledger(*, ledger_id: str, verification_ref: str) -> dict:
    ref = _validate_ref(verification_ref)
    return _post(
        "/api/verify",
        {
            "ledger_id": ledger_id.strip(),
            "verification_ref": ref,
        },
    )
