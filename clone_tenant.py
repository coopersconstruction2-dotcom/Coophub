#!/usr/bin/env python3
"""Provision an isolated Coop tenant clone without copying financial history."""

import argparse
import json
import re
import secrets
import sqlite3
from pathlib import Path

TENANT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}$")


def validate_tenant_id(tenant_id: str) -> str:
    if not TENANT_ID_RE.match(tenant_id):
        raise ValueError(
            "tenant_id must be 2-63 chars: lowercase letters, digits, '_' or '-'."
        )
    return tenant_id


def clone_tenant(
    db_path: Path,
    new_tenant_id: str,
    owner_name: str,
    out_dir: Path,
    rate_limit_per_min: int = 60,
    buffer_pct: float = 0.15,
) -> Path:
    validate_tenant_id(new_tenant_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "SELECT 1 FROM tenants WHERE tenant_id = ?", (new_tenant_id,)
        )
        if cur.fetchone():
            raise ValueError(f"Tenant '{new_tenant_id}' already exists.")

        conn.execute(
            """
            INSERT INTO tenants (tenant_id, owner_name, status)
            VALUES (?, ?, 'active')
            """,
            (new_tenant_id, owner_name),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    # Fresh secrets & reset state — never copy source keys, webhooks, or ledger rows
    config = {
        "tenant_id": new_tenant_id,
        "owner_name": owner_name,
        "status": "active",
        "float_rules": {
            "buffer_pct": buffer_pct,
            "fallback_routing": "queue_retry_then_manual_review",
        },
        "rate_limit_per_min": rate_limit_per_min,
        "verification": {
            "require_trace_id": True,
            "require_settlement_ref_for_settled": True,
            "allowed_rails": ["cash_app", "paypal", "echeck"],
        },
        "credentials": {
            "api_key_placeholder": f"coop_live_{secrets.token_hex(12)}",
            "webhook_secret": secrets.token_hex(24),
            "oauth_tokens": None,
        },
        "ledger_seeded_rows": 0,
    }

    config_path = out_dir / f"{new_tenant_id}.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    config_path.chmod(0o600)
    return config_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Clone an isolated Coop tenant.")
    parser.add_argument("--db", type=Path, default=Path("coop.sqlite3"))
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--owner", default="Steven Cooper")
    parser.add_argument("--out-dir", type=Path, default=Path("tenants"))
    parser.add_argument("--rate-limit", type=int, default=60)
    parser.add_argument("--buffer-pct", type=float, default=0.15)
    args = parser.parse_args()

    out_file = clone_tenant(
        db_path=args.db,
        new_tenant_id=args.tenant_id,
        owner_name=args.owner,
        out_dir=args.out_dir,
        rate_limit_per_min=args.rate_limit,
        buffer_pct=args.buffer_pct,
    )
    print(f"Created tenant '{args.tenant_id}' -> {out_file}")


if __name__ == "__main__":
    main()
