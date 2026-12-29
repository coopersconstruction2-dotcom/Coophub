import hashlib, json, sqlite3, sys, time, urllib.error, urllib.request
from pathlib import Path

DB_PATH = Path(__file__).resolve().with_name("launch_registry.sqlite3")

def connect():
    return sqlite3.connect(DB_PATH)

def record_event(conn, app_id, release_id, action, outcome, detail=""):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS deploy_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id TEXT NOT NULL,
            release_id TEXT,
            action TEXT NOT NULL,
            outcome TEXT NOT NULL,
            detail TEXT,
            created_at INTEGER NOT NULL
        )
    """)
    conn.execute("""
        INSERT INTO deploy_events (app_id, release_id, action, outcome, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (app_id, release_id, action, outcome, detail, int(time.time())))

def cmd_status(app_id="Coop"):
    with connect() as conn:
        row = conn.execute("""
            SELECT app_id, manifest_path, public_base_url, provider,
                   active_release_id, last_known_good_release_id, updated_at
            FROM apps WHERE app_id = ?
        """, (app_id,)).fetchone()
        events = conn.execute("""
            SELECT action, outcome, detail, created_at
            FROM deploy_events WHERE app_id = ? ORDER BY id DESC LIMIT 5
        """, (app_id,)).fetchall() if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='deploy_events'"
        ).fetchone() else []
        print(json.dumps({"app": row, "recent_events": events}, default=str, indent=2))

def cmd_verify(app_id="Coop"):
    with connect() as conn:
        row = conn.execute(
            "SELECT public_base_url, active_release_id FROM apps WHERE app_id = ?",
            (app_id,)
        ).fetchone()
        if not row:
            sys.exit(f"App not found: {app_id}")
        url, rel_id = row
        req = urllib.request.Request(url, headers={"User-Agent": "COOP-LAUNCH/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = resp.status
            ok = 200 <= status < 400
            outcome = "pass" if ok else "fail"
            record_event(conn, app_id, rel_id, "verify", outcome, f"http_{status}")
            conn.commit()
            print(json.dumps({"app_id": app_id, "release_id": rel_id, "url": url, "http_status": status, "ok": ok}))
            if not ok:
                sys.exit(1)
        except urllib.error.HTTPError as e:
            record_event(conn, app_id, rel_id, "verify", "fail", f"http_{e.code}")
            conn.commit()
            print(json.dumps({"app_id": app_id, "release_id": rel_id, "url": url, "http_status": e.code, "ok": False}))
            sys.exit(1)
        except Exception as e:
            record_event(conn, app_id, rel_id, "verify", "error", str(e))
            conn.commit()
            print(json.dumps({"app_id": app_id, "release_id": rel_id, "url": url, "ok": False, "error": str(e)}))
            sys.exit(1)

def cmd_rollback(app_id="Coop"):
    with connect() as conn:
        row = conn.execute(
            "SELECT active_release_id, last_known_good_release_id FROM apps WHERE app_id = ?",
            (app_id,)
        ).fetchone()
        if not row or not row[1]:
            sys.exit("No last_known_good_release_id available")
        active, lkg = row
        now = int(time.time())
        conn.execute("UPDATE apps SET active_release_id = ?, updated_at = ? WHERE app_id = ?", (lkg, now, app_id))
        record_event(conn, app_id, lkg, "rollback", "ok", f"from={active}")
        conn.commit()
    print(json.dumps({"app_id": app_id, "from": active, "to": lkg, "status": "rolled_back"}))


def cmd_dispatch_hourly(app_id=None):
    hour_bucket = time.strftime("%Y-%m-%dT%H:00Z", time.gmtime())
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS dispatch_outbox (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_key TEXT UNIQUE NOT NULL,
                app_id TEXT NOT NULL,
                release_id TEXT,
                platform TEXT NOT NULL,
                locale TEXT NOT NULL,
                target_url TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
        """)
        rows = conn.execute(
            "SELECT app_id, manifest_path, public_base_url, active_release_id FROM apps"
            + (" WHERE app_id = ?" if app_id else ""),
            (app_id,) if app_id else (),
        ).fetchall()

        queued = 0
        for aid, mpath, base_url, rel_id in rows:
            data = json.loads(Path(mpath).read_text())
            platforms = data.get("platforms") or ["web"]
            locales = data.get("locales") or [{"locale": "en-US"}]
            plat_names = [x.get("id") or x.get("name") or str(x) if isinstance(x, dict) else str(x) for x in platforms]
            loc_names = [x.get("locale") or str(x) if isinstance(x, dict) else str(x) for x in locales]

            for plat in plat_names:
                for loc in loc_names:
                    slot_key = f"{hour_bucket}:{aid}:{plat}:{loc}"
                    cur = conn.execute("""
                        INSERT OR IGNORE INTO dispatch_outbox
                            (slot_key, app_id, release_id, platform, locale, target_url, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, 'queued_hourly', ?)
                    """, (slot_key, aid, rel_id, plat, loc, base_url, int(time.time())))
                    if cur.rowcount:
                        queued += 1
            record_event(conn, aid, rel_id, "dispatch_hourly", "queued", f"bucket={hour_bucket}")
        conn.commit()
    print(json.dumps({"hour_bucket": hour_bucket, "queued_items": queued}))


def cmd_drain_outbox(mode="dry-run", limit=20):
    if mode == "approve":
        raise SystemExit("BLOCKED: explicit owner authorization is not implemented")
    if mode != "dry-run":
        raise SystemExit("BLOCKED: unsupported dispatch mode")
    approved = False
    with connect() as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(dispatch_outbox)").fetchall()}
        for col, ddl in [
            ("payload_sha256", "ALTER TABLE dispatch_outbox ADD COLUMN payload_sha256 TEXT"),
            ("latency_ms", "ALTER TABLE dispatch_outbox ADD COLUMN latency_ms INTEGER"),
            ("gate_status", "ALTER TABLE dispatch_outbox ADD COLUMN gate_status TEXT"),
            ("updated_at", "ALTER TABLE dispatch_outbox ADD COLUMN updated_at INTEGER"),
        ]:
            if col not in cols:
                conn.execute(ddl)

        rows = conn.execute("""
            SELECT id, slot_key, app_id, release_id, platform, locale, target_url, status
            FROM dispatch_outbox
            WHERE status IN ('queued_hourly', 'dry_run_ok')
            ORDER BY id ASC
            LIMIT ?
        """, (int(limit),)).fetchall()

        processed = 0
        gated = 0
        now = int(time.time())
        for row_id, slot_key, aid, rel_id, plat, loc, url, cur_status in rows:
            payload = f"{slot_key}|{aid}|{rel_id}|{plat}|{loc}|{url}".encode("utf-8")
            digest = hashlib.sha256(payload).hexdigest()

            if plat == "social_and_community_feeds" and not approved:
                conn.execute("""
                    UPDATE dispatch_outbox
                    SET status = 'dry_run_ok',
                        payload_sha256 = ?,
                        gate_status = 'gated_no_creds',
                        updated_at = ?
                    WHERE id = ?
                """, (digest, now, row_id))
                gated += 1
                processed += 1
                continue

            latency_ms = None
            if plat in ("web_pwa", "ios_web_app") and url.startswith("https://"):
                t0 = time.monotonic()
                try:
                    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "COOP-LAUNCH/0.2"})
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        latency_ms = int((time.monotonic() - t0) * 1000)
                except Exception:
                    latency_ms = -1

            if not approved:
                conn.execute("""
                    UPDATE dispatch_outbox
                    SET status = 'dry_run_ok',
                        payload_sha256 = ?,
                        latency_ms = COALESCE(?, latency_ms),
                        gate_status = 'dry_run_verified',
                        updated_at = ?
                    WHERE id = ?
                """, (digest, latency_ms, now, row_id))
            else:
                conn.execute("""
                    UPDATE dispatch_outbox
                    SET status = 'dispatched_local',
                        payload_sha256 = ?,
                        latency_ms = COALESCE(?, latency_ms),
                        gate_status = 'approved_local',
                        updated_at = ?
                    WHERE id = ?
                """, (digest, latency_ms, now, row_id))
                record_event(conn, aid, rel_id, "drain_outbox", "dispatched_local", f"{plat}:{loc}:{digest[:12]}")
            processed += 1
        conn.commit()
    print(json.dumps({"mode": mode, "processed": processed, "gated_social": gated}))

def cmd_rollback_plan(app_id="Coop"):
    with connect() as conn:
        app = conn.execute(
            "SELECT active_release_id, last_known_good_release_id, public_base_url FROM apps WHERE app_id = ?",
            (app_id,),
        ).fetchone()
        if not app:
            sys.exit(f"App not found: {app_id}")
        active, lkg, url = app
        rel = None
        if lkg:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(releases)").fetchall()}
            has_ref = "release_ref" in cols
            q = (
                "SELECT release_id, manifest_sha256, status, release_ref, rollback_notes FROM releases WHERE release_id = ?"
                if has_ref else
                "SELECT release_id, manifest_sha256, status, NULL, NULL FROM releases WHERE release_id = ?"
            )
            rel = conn.execute(q, (lkg,)).fetchone()
    print(json.dumps({
        "app_id": app_id,
        "url": url,
        "active_release_id": active,
        "last_known_good_release_id": lkg,
        "target_release": rel,
        "note": "Confirm git tag or Netlify deploy ID before running rollback",
    }, indent=2))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    app = sys.argv[2] if len(sys.argv) > 2 else "Coop"
    if cmd == "status":
        cmd_status(app)
    elif cmd == "verify":
        cmd_verify(app)
    elif cmd == "rollback-plan":
        cmd_rollback_plan(app)
    elif cmd == "rollback":
        cmd_rollback(app)
    elif cmd == "dispatch-hourly":
        cmd_dispatch_hourly(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "drain-outbox":
        mode = sys.argv[2] if len(sys.argv) > 2 else "dry-run"
        lim = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        cmd_drain_outbox(mode, lim)
    else:
        sys.exit(f"Unknown command: {cmd}")
