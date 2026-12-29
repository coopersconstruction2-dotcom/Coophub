import os
import sqlite3
import socket
from flask import Flask, jsonify

app = Flask(__name__)

BASE = os.path.expanduser("~/coop")
DB_PATH = os.path.join(BASE, "coop.sqlite3")
LEDGER_PATH = os.path.join(BASE, "office_ledger.sqlite3")


def connect_readonly(path):
    if not os.path.exists(path):
        return None
    return sqlite3.connect(
        "file:" + path + "?mode=ro", uri=True
    )


def cols(cur, table):
    exists = cur.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,)
    ).fetchone()
    if not exists:
        return set()
    return {
        r[1] for r in
        cur.execute(f'PRAGMA table_info("{table}")').fetchall()
    }


def table_count(cur, table):
    if not cols(cur, table):
        return None
    return cur.execute(
        f'SELECT COUNT(*) FROM "{table}"'
    ).fetchone()[0]


def tcp_status(port):
    try:
        with socket.create_connection(
            ("127.0.0.1", int(port)), timeout=0.5
        ):
            return "ACTIVE"
    except OSError:
        return "INACTIVE"


@app.get("/api/office-stats")
def office_stats():
    result = {
        "active_in_app": 0,
        "total_owners": 0,
        "settled_purchases": 0,
        "settled_revenue": 0,
        "businesses": [],
        "divisions": [],
        "visitors": {},
        "signins": {},
        "system_health": {}
    }

    result["service_health"] = {
        "watch_lounge_8772": tcp_status(8772),
        "watch_lounge_secondary_8770": tcp_status(8770),
        "phone_hub_8788": tcp_status(8788),
        "phone_video_8790": tcp_status(8790),
        "booking_8085": tcp_status(8085),
        "static_web_8787": tcp_status(8787),
        "webhook_reconciler_5055": tcp_status(5055)
    }

    business_status_by_slug = {}

    con = connect_readonly(DB_PATH)
    if con:
        try:
            cur = con.cursor()

            s = cols(cur, "sessions")
            if {"session_id", "last_seen"} <= s:
                result["active_in_app"] = cur.execute(
                    """SELECT COUNT(DISTINCT session_id)
                    FROM sessions
                    WHERE last_seen >= datetime('now','-5 minutes')"""
                ).fetchone()[0]

            i = cols(cur, "app_installs")
            if "user_id" in i:
                result["total_owners"] = cur.execute(
                    """SELECT COUNT(DISTINCT user_id)
                    FROM app_installs"""
                ).fetchone()[0]

            p = cols(cur, "payout_queue")
            if {"status", "amount"} <= p:
                r = cur.execute(
                    """SELECT COUNT(*), COALESCE(SUM(amount),0)
                    FROM payout_queue WHERE status='settled'"""
                ).fetchone()
                result["settled_purchases"] = r[0]
                result["settled_revenue"] = r[1]

            result["system_health"]["company_database"] = "AVAILABLE"
        finally:
            con.close()
    else:
        result["system_health"]["company_database"] = "UNAVAILABLE"

    con = connect_readonly(LEDGER_PATH)
    if con:
        try:
            cur = con.cursor()

            if cols(cur, "businesses"):
                fields = cols(cur, "businesses")
                rows = cur.execute(
                    "SELECT * FROM businesses"
                ).fetchall()
                names = [
                    x[0] for x in cur.description
                ]
                for row in rows:
                    item = dict(zip(names, row))
                    slug = item.get("slug")

                    # Only verified registry-to-service mapping.
                    port = {"movies": 8772}.get(slug)
                    status = (
                        tcp_status(port)
                        if port is not None
                        else "UNKNOWN"
                    )

                    business_status_by_slug[slug] = status

                    result["businesses"].append({
                        "slug": slug,
                        "name": item.get("name"),
                        "zone": item.get("zone"),
                        "registered": True,
                        "operational_status": status,
                        "status_note": (
                            "Service responding"
                            if status == "ACTIVE"
                            else "Service not responding"
                            if status == "INACTIVE"
                            else "Live operation not verified"
                        )
                    })

            if cols(cur, "visits"):
                v = cols(cur, "visits")
                if {"slug", "visitor_ref", "is_test"} <= v:
                    rows = cur.execute("""
                        SELECT slug,
                        COUNT(*) AS visits,
                        COUNT(DISTINCT NULLIF(visitor_ref,'')) AS visitors
                        FROM visits
                        WHERE COALESCE(is_test,0)=0
                        GROUP BY slug
                    """).fetchall()
                    result["visitors"] = {
                        r[0]: {"visits": r[1], "visitors": r[2]}
                        for r in rows
                    }

            if cols(cur, "sign_ins"):
                s = cols(cur, "sign_ins")
                if "status" in s:
                    rows = cur.execute("""
                        SELECT status, COUNT(*)
                        FROM sign_ins GROUP BY status
                    """).fetchall()
                    result["signins"] = {
                        str(r[0]): r[1] for r in rows
                    }

            result["system_health"]["office_database"] = "AVAILABLE"
        finally:
            con.close()
    else:
        result["system_health"]["office_database"] = "UNAVAILABLE"

    # Divisions reuse existing registry entries.
    result["divisions"] = [
        {
            "parent": "Coop Cable & Internet",
            "division": "Cable",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Cable & Internet",
            "division": "Wi-Fi",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Cable & Internet",
            "division": "Internet",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Studio",
            "division": "Studio",
            "registry_slug": "coop-sounds"
        }
    ]

    for division in result["divisions"]:
        status = business_status_by_slug.get(
            division["registry_slug"], "UNKNOWN"
        )
        division["operational_status"] = status
        division["status_note"] = (
            "Inherited from registered parent; "
            "not independently monitored"
        )

    # Additional read-only reporting from existing company database.
    extra = connect_readonly(DB_PATH)
    if extra:
        try:
            xcur = extra.cursor()

            def status_summary(table):
                if {"status"} <= cols(xcur, table):
                    return {
                        str(r[0] or "UNKNOWN"): r[1]
                        for r in xcur.execute(
                            f'SELECT status, COUNT(*) FROM "{table}" GROUP BY status'
                        )
                    }
                return {}

            # Existing Studio records: stored status is not proof of live operation.
            result["studio"] = {}
            for table in ("studio_sessions", "studio_platforms", "profit_streams"):
                if cols(xcur, table):
                    result["studio"][table] = {
                        "records": table_count(xcur, table),
                        "by_status": status_summary(table)
                    }

            # Lead pipeline: quoted amounts are not earned revenue.
            if {"status", "quoted_amount"} <= cols(xcur, "real_leads"):
                r = xcur.execute("""
                    SELECT COUNT(*), COALESCE(SUM(quoted_amount), 0)
                    FROM real_leads
                """).fetchone()
                result["lead_pipeline"] = {
                    "records": r[0],
                    "quoted_amount": float(r[1] or 0),
                    "by_status": status_summary("real_leads"),
                    "financial_classification": "QUOTED_NOT_EARNED"
                }

            # Payment and payout counts are reported separately from verified receipts.
            result["payment_reporting"] = {}
            for table in (
                "payment_requests", "payout_queue",
                "payment_receipts", "verified_receipts", "settlements"
            ):
                if cols(xcur, table):
                    result["payment_reporting"][table] = {
                        "records": table_count(xcur, table),
                        "by_status": status_summary(table)
                    }

        finally:
            extra.close()
    else:
        result["system_health"]["company_reporting"] = "UNAVAILABLE"

    result["system_health"]["api"] = "AVAILABLE"
    result["financial_note"] = (
        "Settled database records are reported separately; "
        "settled status alone does not independently verify receipt."
    )

    result["settled_revenue_classification"] = (
        "SETTLED_STATUS_NOT_INDEPENDENTLY_RECEIPT_VERIFIED"
    )

    return jsonify(result)


@app.get("/office")
def office_page():
    with open(os.path.join(BASE, "office.html"), encoding="utf-8") as f:
        return f.read(), 200, {
            "Content-Type": "text/html; charset=utf-8"
        }


from flask import Blueprint as _Blueprint
import coop_self_host as _coop_sh

_self_host_bp = _Blueprint("coop_self_host", __name__)

@_self_host_bp.get("/api/governance")
def _api_governance():
    return jsonify(_coop_sh.governance_status())

@_self_host_bp.post("/api/governance/flag")
def _api_governance_flag():
    payload = request.get_json(silent=True) or {}
    res = _coop_sh.set_governance_flag(
        key=str(payload.get("key", "")),
        value=str(payload.get("value", "")),
        confirm_phrase=str(payload.get("confirm_phrase", "")),
        actor=str(payload.get("actor", "owner")),
    )
    return jsonify(res), (200 if res.get("ok") else 400)

@_self_host_bp.get("/api/snapshots")
def _api_snapshots():
    return jsonify({"snapshots": _coop_sh.list_snapshots()})

@_self_host_bp.post("/api/snapshots/create")
def _api_snapshots_create():
    return jsonify(_coop_sh.create_snapshot())

@_self_host_bp.get("/api/snapshots/<name>/verify")
def _api_snapshots_verify(name):
    return jsonify(_coop_sh.verify_snapshot(name))

app.register_blueprint(_self_host_bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765)
