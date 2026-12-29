import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from security.secure_store import encrypt_secret
from database.db import connect as connect_db

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / CONFIG["database"]
PLATFORMS = set(CONFIG["platforms"])


def now():
    return datetime.now(timezone.utc).isoformat()


def connect():
    conn = connect_db(db_path=DB)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def ensure_schema():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS account_credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL UNIQUE,
                access_token_encrypted TEXT NOT NULL,
                refresh_token_encrypted TEXT,
                expires_at TEXT,
                scopes_json TEXT NOT NULL DEFAULT '[]',
                credential_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(account_id) REFERENCES social_accounts(id)
            )
        """)


def register_account(platform, account_name, external_account_id):
    platform = platform.lower().strip()

    if platform not in PLATFORMS:
        raise ValueError("Unsupported platform")
    if not account_name.strip() or not external_account_id.strip():
        raise ValueError("Account name and platform account ID are required")

    ensure_schema()

    with connect() as conn:
        existing = conn.execute(
            """SELECT id FROM social_accounts
            WHERE platform=? AND external_account_id=?""",
            (platform, external_account_id)
        ).fetchone()

        if existing:
            raise ValueError("Account is already registered")

        cursor = conn.execute(
            """INSERT INTO social_accounts
            (platform, account_name, external_account_id,
             connection_status, created_at, updated_at)
            VALUES (?, ?, ?, 'NOT_CONNECTED', ?, ?)""",
            (platform, account_name.strip(),
             external_account_id.strip(), now(), now())
        )

        account_id = cursor.lastrowid

        conn.execute(
            """INSERT INTO audit_log
            (event, details, created_at) VALUES (?, ?, ?)""",
            ("ACCOUNT_REGISTERED",
             f"Account {account_id}: {platform}", now())
        )

        return account_id


def store_credentials(account_id, access_token,
                      refresh_token=None, expires_at=None, scopes=None):
    if not isinstance(access_token, str) or not access_token:
        raise ValueError("Access token is required")

    access_encrypted = encrypt_secret(access_token)
    refresh_encrypted = (
        encrypt_secret(refresh_token) if refresh_token else None
    )
    scopes_json = json.dumps(scopes or [])

    ensure_schema()

    with connect() as conn:
        account = conn.execute(
            "SELECT id FROM social_accounts WHERE id=?",
            (account_id,)
        ).fetchone()

        if not account:
            raise ValueError("Registered account not found")

        conn.execute(
            """INSERT INTO account_credentials
            (account_id, access_token_encrypted,
             refresh_token_encrypted, expires_at, scopes_json,
             credential_status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'UNVERIFIED', ?, ?)
            ON CONFLICT(account_id) DO UPDATE SET
            access_token_encrypted=excluded.access_token_encrypted,
            refresh_token_encrypted=excluded.refresh_token_encrypted,
            expires_at=excluded.expires_at,
            scopes_json=excluded.scopes_json,
            credential_status='UNVERIFIED',
            updated_at=excluded.updated_at""",
            (account_id, access_encrypted, refresh_encrypted,
             expires_at, scopes_json, now(), now())
        )

        conn.execute(
            """INSERT INTO audit_log
            (event, details, created_at) VALUES (?, ?, ?)""",
            ("CREDENTIALS_STORED_UNVERIFIED",
             f"Account {account_id}", now())
        )


def list_accounts():
    ensure_schema()
    with connect() as conn:
        return conn.execute("""
            SELECT id, platform, account_name,
                   external_account_id, connection_status
            FROM social_accounts ORDER BY id
        """).fetchall()
