import sys, json, sqlite3, datetime, pathlib

DB = "/data/data/com.termux/files/home/coop/coop.sqlite3"
OUT = pathlib.Path("/sdcard/Download/coop_system_state.json")

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sync():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    ts = [
        r["name"]
        for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    snap = {
        "exported_at": utc_now(),
        "db_path": DB,
        "payment_rails": ["cash_app", "paypal", "echeck"],
        "tables": {},
    }
    for t in ts:
        snap["tables"][t] = {
            "count": c.execute(f"SELECT COUNT(*) AS n FROM {t}").fetchone()["n"],
            "columns": [col["name"] for col in c.execute(f"PRAGMA table_info({t})")],
            "rows": [dict(r) for r in c.execute(f"SELECT * FROM {t} LIMIT 50")],
        }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snap, indent=2))
    print("Synced", len(ts), "tables ->", OUT)
    c.close()

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "sync"
    now = utc_now()

    if mode == "sync":
        sync()
    elif mode == "deal" and len(sys.argv) >= 4:
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO local_pulse
               (pulse_type, title, day_window, place_name, lat, lon, metric_note, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("mon_fri_deals", sys.argv[2], "Mon-Fri", "Arlington, TX", 32.7357, -97.1081, sys.argv[3], "Added via coop_ops.py", now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "gas" and len(sys.argv) >= 4:
        extra = sys.argv[4] if len(sys.argv) >= 5 else "Verified receipt only | Zero simulated payouts"
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO local_pulse
               (pulse_type, title, day_window, place_name, lat, lon, metric_note, details, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("gas_price", sys.argv[2], "Daily", "Arlington, TX", 32.7357, -97.1081, sys.argv[3], extra, now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "vendor" and len(sys.argv) >= 5:
        pct = float(sys.argv[3])
        rail = sys.argv[4]
        c = sqlite3.connect(DB)
        cols = [r[1] for r in c.execute("PRAGMA table_info(vendor_plugins)").fetchall()]
        vals = {
            "hub_slug": "arlington-dfw",
            "business_name": sys.argv[2],
            "promo_offer": "",
            "contact_info": "",
            "preferred_rail": rail,
            "status": "active_draft",
            "created_at": now,
            "commission_pct": pct,
            "flat_fee_usd": 0.0,
            "shop_category": "general",
            "assistant_pitch": "Settled only after verified receipt.",
        }
        use = [k for k in cols if k != "id" and k in vals]
        c.execute(
            f"INSERT INTO vendor_plugins ({','.join(use)}) VALUES ({','.join(['?'] * len(use))})",
            [vals[k] for k in use],
        )
        c.commit()
        c.close()
        sync()
    elif mode == "receipt" and len(sys.argv) >= 5:
        amt = float(sys.argv[2])
        label = sys.argv[3]
        rail = sys.argv[4]
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO verified_receipts
               (source_stream, counterparty, rail, amount_usd, verification_state, confirmation_ref, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("coop_ops", label, rail, amt, "unverified", "", "Logged via coop_ops.py receipt", now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "session" and len(sys.argv) >= 4:
        rail = sys.argv[4] if len(sys.argv) >= 5 else "cash_app"
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO studio_sessions
               (room_name, episode_title, guest_or_host, rail, notes, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Coop Show Room #1: Morning & Crew Talk", sys.argv[2], sys.argv[3], rail, "Logged via coop_ops.py session", "draft_ready", now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "pod" and len(sys.argv) >= 4:
        rail = sys.argv[4] if len(sys.argv) >= 5 else "paypal"
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO studio_sessions
               (room_name, episode_title, guest_or_host, rail, notes, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Coop Podcast Suite #5: Shop & Remodel Field Cast", sys.argv[2], sys.argv[3], rail, "Logged via coop_ops.py pod", "draft_ready", now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "sounds" and len(sys.argv) >= 4:
        rail = sys.argv[4] if len(sys.argv) >= 5 else "cash_app"
        c = sqlite3.connect(DB)
        c.execute(
            """INSERT INTO studio_sessions
               (room_name, episode_title, guest_or_host, rail, notes, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Coop Sounds: Rap Studio & Label Room", sys.argv[2], sys.argv[3], rail, "Logged via coop_ops.py sounds", "draft_ready", now),
        )
        c.commit()
        c.close()
        sync()
    elif mode == "backup":
        bdir = pathlib.Path("/data/data/com.termux/files/home/coop/backups")
        bdir.mkdir(parents=True, exist_ok=True)
        b_stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
        dest = bdir / f"coop_{b_stamp}.sqlite3"
        src_c = sqlite3.connect(DB)
        dst_c = sqlite3.connect(str(dest))
        src_c.backup(dst_c)
        dst_c.close()
        src_c.close()
        sync()
        print("Backed up ->", dest)
    else:
        print("Usage: python3 coop_ops.py [sync | deal <title> <price_note> | gas <station> <price_note> [details] | vendor <name> <pct> <rail> | receipt <amt> <label> <rail> | session <episode> <guest> [rail] | pod <episode> <guest> [rail] | sounds <episode> <guest> [rail] | backup]")

if __name__ == "__main__":
    main()
