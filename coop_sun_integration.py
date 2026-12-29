import sqlite3, json, shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "coop"
STAMP = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

DBS = {
    "identity": ROOT / "coop_direct_publish/identity/identity.sqlite3",
    "publishing": ROOT / "coop_direct_publish/database/coop_publishing.sqlite3",
    "office": ROOT / "office_ledger.sqlite3",
    "app": ROOT / "app/coop.sqlite3",
    "travel": ROOT / "app/coop_travel.sqlite3",
}

def connect(path, readonly=False):
    uri = f"file:{path}?mode=ro" if readonly else str(path)
    db = sqlite3.connect(uri, uri=readonly)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def require_tables(db, names, label):
    existing = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    missing = set(names) - existing
    if missing:
        raise RuntimeError(f"{label}: missing tables {sorted(missing)}")

def count(db, table):
    return db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]

def main():
    for name, path in DBS.items():
        if not path.is_file():
            raise RuntimeError(f"Missing database: {name}: {path}")

    # Read-only preflight. Stop before changing anything if assumptions fail.
    pub = connect(DBS["publishing"], True)
    ident = connect(DBS["identity"], True)
    office = connect(DBS["office"], True)
    app = connect(DBS["app"], True)
    travel = connect(DBS["travel"], True)

    require_tables(pub, ["coop_stars"], "Publishing")
    require_tables(ident, ["identities", "external_accounts",
                           "identity_audit"], "Identity")
    require_tables(office, ["businesses", "visits", "sign_ins"], "Office")
    require_tables(app, ["tasks", "prospects", "payout_queue"], "App")
    require_tables(travel, ["travel_bookings", "customer_rewards",
                            "revenue_ledger"], "Travel")

    star_cols = {r["name"] for r in pub.execute(
        "PRAGMA table_info(coop_stars)"
    )}
    needed = {"star_id", "display_name", "identity_status"}
    if not needed.issubset(star_cols):
        raise RuntimeError(f"Unexpected coop_stars schema: {star_cols}")

    stars = pub.execute("""
        SELECT star_id, display_name, identity_status
        FROM coop_stars ORDER BY star_id
    """).fetchall()

    star_ids = [r["star_id"] for r in stars]
    if len(stars) != 50 or len(set(star_ids)) != 50:
        raise RuntimeError(
            f"Expected 50 unique registered Stars; found {len(stars)}"
        )

    identity_cols = {r["name"] for r in ident.execute(
        "PRAGMA table_info(identities)"
    )}
    if not {"id", "coop_identity_id", "identity_type",
            "display_name", "status", "created_at"}.issubset(identity_cols):
        raise RuntimeError("Unexpected identities table schema")

    for db in (pub, ident, office, app, travel):
        db.close()

    # Back up all five databases using SQLite's online backup API.
    backup_dir = ROOT / "coop_sun_backups" / STAMP
    backup_dir.mkdir(parents=True, exist_ok=False)

    for name, path in DBS.items():
        source = connect(path, True)
        destination_path = backup_dir / f"{name}.sqlite3"
        destination = sqlite3.connect(str(destination_path))
        source.backup(destination)
        destination.close()
        source.close()

        check = sqlite3.connect(str(destination_path))
        result = check.execute("PRAGMA integrity_check").fetchone()[0]
        check.close()
        if result != "ok":
            raise RuntimeError(f"Backup integrity failure: {name}: {result}")

    # Extend the existing identity database; do not create another customer DB.
    db = connect(DBS["identity"])
    try:
        db.execute("BEGIN IMMEDIATE")

        db.execute("""
            CREATE TABLE IF NOT EXISTS star_integrations (
                star_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                registry_identity_status TEXT NOT NULL,
                integration_status TEXT NOT NULL
                    DEFAULT 'READY_NO_CUSTOMER_LINKS',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS identity_source_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                identity_id INTEGER NOT NULL,
                star_id TEXT NOT NULL,
                source_system TEXT NOT NULL,
                source_table TEXT NOT NULL,
                source_record_key TEXT NOT NULL,
                match_method TEXT NOT NULL CHECK (
                    match_method IN (
                        'OWNER_VERIFIED',
                        'ACCOUNT_VERIFIED',
                        'PROVIDER_VERIFIED'
                    )
                ),
                verification_status TEXT NOT NULL CHECK (
                    verification_status IN (
                        'VERIFIED', 'PENDING', 'REVOKED'
                    )
                ),
                evidence_ref TEXT,
                created_at TEXT NOT NULL,
                revoked_at TEXT,
                UNIQUE(source_system, source_table, source_record_key),
                FOREIGN KEY(identity_id) REFERENCES identities(id),
                FOREIGN KEY(star_id) REFERENCES star_integrations(star_id)
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_identity_source_identity
            ON identity_source_links(identity_id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_identity_source_star
            ON identity_source_links(star_id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_identity_source_status
            ON identity_source_links(verification_status)
        """)

        now = datetime.now(timezone.utc).isoformat()
        for star in stars:
            db.execute("""
                INSERT INTO star_integrations
                    (star_id, display_name, registry_identity_status,
                     integration_status, created_at, updated_at)
                VALUES (?, ?, ?, 'READY_NO_CUSTOMER_LINKS', ?, ?)
                ON CONFLICT(star_id) DO UPDATE SET
                    display_name=excluded.display_name,
                    registry_identity_status=excluded.registry_identity_status,
                    updated_at=excluded.updated_at
            """, (star["star_id"], star["display_name"],
                  star["identity_status"], now, now))

        db.execute("""
            INSERT INTO identity_audit(identity_id, event, details, created_at)
            VALUES(NULL, ?, ?, ?)
        """, (
            'COOP_SUN_INTEGRATION_BUILT',
            'Registered 50 Star integration endpoints; no customer identities or source links were created.',
            now
        ))

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    # Produce a factual read-only report from the existing source databases.
    ident = connect(DBS["identity"], True)
    pub = connect(DBS["publishing"], True)
    office = connect(DBS["office"], True)
    app = connect(DBS["app"], True)
    travel = connect(DBS["travel"], True)

    report = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "backup_directory": str(backup_dir),
        "status": "PRIVATE_INTEGRATION_BUILT",
        "stars_registered": count(ident, "star_integrations"),
        "customer_identities": count(ident, "identities"),
        "external_account_links": count(ident, "external_accounts"),
        "verified_source_links": ident.execute(
            "SELECT COUNT(*) FROM identity_source_links "
            "WHERE verification_status='VERIFIED'"
        ).fetchone()[0],
        "pending_source_links": ident.execute(
            "SELECT COUNT(*) FROM identity_source_links "
            "WHERE verification_status='PENDING'"
        ).fetchone()[0],
        "office_businesses": count(office, "businesses"),
        "office_visit_records": count(office, "visits"),
        "office_sign_in_records": count(office, "sign_ins"),
        "app_tasks": count(app, "tasks"),
        "app_prospects": count(app, "prospects"),
        "app_payout_queue_records": count(app, "payout_queue"),
        "travel_bookings": count(travel, "travel_bookings"),
        "travel_reward_statuses": [
            dict(r) for r in travel.execute(
                "SELECT status, COUNT(*) AS records "
                "FROM customer_rewards GROUP BY status ORDER BY status"
            )
        ],
        "travel_revenue_ledger_statuses": [
            dict(r) for r in travel.execute(
                "SELECT verification_status, COUNT(*) AS records "
                "FROM revenue_ledger GROUP BY verification_status"
            )
        ],
        "publishing_jobs": count(pub, "publishing_jobs"),
        "public_deployment": False,
        "customer_records_imported": 0,
        "historical_records_modified": 0
    }

    # Ensure the 50-Star integration rows and foreign-key structure are valid.
    fk_errors = list(ident.execute("PRAGMA foreign_key_check"))
    report["identity_foreign_key_errors"] = len(fk_errors)
    if report["stars_registered"] != 50 or fk_errors:
        raise RuntimeError("Post-build verification failed")

    out_dir = ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "coop_sun_integration_report.json"
    out_file.write_text(json.dumps(report, indent=2))

    for db in (ident, pub, office, app, travel):
        db.close()

    print("\n===== COOP SUN BUILD VERIFIED =====")
    print(json.dumps(report, indent=2))
    print("\nReport:", out_file)
    print("Backups:", backup_dir)
    print("No customer identities created.")
    print("No public deployment or financial action performed.")

if __name__ == "__main__":
    main()
