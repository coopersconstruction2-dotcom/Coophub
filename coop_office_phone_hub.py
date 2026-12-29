#!/usr/bin/env python3
"""
Coop All-In-One Virtual Office, Global Free Phone, Company Ad Network & Music Lounge
Runs on 127.0.0.1:8788 behind Cloudflare Tunnel.
- Member Sign-In & Registration (Free Phone & Virtual Office User Accounts)
- Owner Front-Desk PIN Sign-In (protects Revenue Ledger & Payout Settings, default PIN: 7171)
- Direct Cash App, PayPal & eCheck buttons + Company Ad Network + Coop Sounds Lounge
"""

import os
import sqlite3
import urllib.parse
import hashlib
import secrets
from http import cookies
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import html

DB_PATH = os.path.expanduser("~/coop/coop_master_ops.sqlite3")
URL_FILE = os.path.expanduser("~/coop/live_public_url.txt")
PORT = 8789

DEFAULT_CPA_BOUNTY = 25.00
DEFAULT_MONTHLY_AD_REV = 4.50
DEFAULT_OWNER_PIN = os.environ.get("COOP_PIN", "7171")

SESSIONS = {}


def hash_secret(raw_secret, salt="coop_salt_2026"):
    return hashlib.sha256(f"{salt}:{raw_secret}".encode("utf-8")).hexdigest()


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            full_name TEXT NOT NULL,
            login_id TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            country_region TEXT DEFAULT 'United States',
            phone_number_assigned TEXT DEFAULT 'Pending Activation',
            plan_tier TEXT DEFAULT 'Free Core ($0/mo)'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS office_leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            member_id INTEGER DEFAULT NULL,
            full_name TEXT NOT NULL,
            contact_info TEXT NOT NULL,
            country_region TEXT DEFAULT 'United States',
            account_type TEXT DEFAULT 'Individual',
            service_lane TEXT DEFAULT 'Free Phone Service',
            plan_tier TEXT DEFAULT 'Free Core ($0/mo)',
            selected_extras TEXT DEFAULT '',
            monthly_revenue REAL DEFAULT 0.0,
            one_time_revenue REAL DEFAULT 0.0,
            free_tier_cpa_rev REAL DEFAULT 25.0,
            free_tier_ad_mrr REAL DEFAULT 4.5,
            payment_method TEXT DEFAULT 'None ($0 Free Tier)',
            status TEXT DEFAULT 'New Intake',
            notes TEXT DEFAULT ''
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sponsor_ads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            company_name TEXT NOT NULL,
            headline TEXT NOT NULL,
            offer_text TEXT NOT NULL,
            target_url TEXT NOT NULL,
            placement_tier TEXT DEFAULT 'Featured Banner ($99/mo)',
            monthly_fee REAL DEFAULT 99.0,
            clicks INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Active'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS hub_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    existing_cols = {row[1] for row in cur.execute("PRAGMA table_info(office_leads)").fetchall()}
    if "free_tier_cpa_rev" not in existing_cols:
        cur.execute("ALTER TABLE office_leads ADD COLUMN free_tier_cpa_rev REAL DEFAULT 25.0")
    if "free_tier_ad_mrr" not in existing_cols:
        cur.execute("ALTER TABLE office_leads ADD COLUMN free_tier_ad_mrr REAL DEFAULT 4.5")
    if "service_lane" not in existing_cols:
        cur.execute("ALTER TABLE office_leads ADD COLUMN service_lane TEXT DEFAULT 'Free Phone Service'")
    if "member_id" not in existing_cols:
        cur.execute("ALTER TABLE office_leads ADD COLUMN member_id INTEGER DEFAULT NULL")

    defaults = [
        ("partner_redirect_url", ""),
        ("cpa_bounty_amount", str(DEFAULT_CPA_BOUNTY)),
        ("cashapp_handle", ""),
        ("paypal_handle", ""),
        ("echeck_instructions", "Request eCheck routing/invoice confirmation via Coop Virtual Office"),
        ("owner_pin_hash", hash_secret(DEFAULT_OWNER_PIN)),
    ]
    for k, v in defaults:
        cur.execute("INSERT OR IGNORE INTO hub_settings (key, value) VALUES (?, ?)", (k, v))

    ad_count = cur.execute("SELECT COUNT(*) FROM sponsor_ads").fetchone()[0]
    if ad_count == 0:
        now = datetime.now(timezone.utc).isoformat()
        house_ads = [
            (now, "Cooper's Construction (Dallas / DFW)", "Commercial & Residential Remodeling",
             "Demolition, plumbing, build-outs & aesthetic repairs — request a direct project estimate.", "#book", "House Featured", 0.0, 0, "Active"),
            (now, "Coop Sounds — All-Genre Studio & Hub", "R&B/Soul • Pop • Country • Podcasting",
             "Book studio, podcast, show, or content creation windows with direct scheduling.", "#book", "House Featured", 0.0, 0, "Active"),
            (now, "Coop Local-First Software & Automation", "Custom Python & SQLite Edge Systems",
             "Private, encrypted local-first workflows, tracking & business automation built to order.", "#book", "House Featured", 0.0, 0, "Active"),
        ]
        cur.executemany(
            """INSERT INTO sponsor_ads
            (created_at, company_name, headline, offer_text, target_url, placement_tier, monthly_fee, clicks, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            house_ads,
        )
    conn.commit()
    conn.close()


def get_setting(key, default=""):
    conn = get_db()
    row = conn.execute("SELECT value FROM hub_settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_db()
    conn.execute(
        "INSERT INTO hub_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


EXTRAS_CATALOG = {
    "express_setup": ("Priority Express Activation & White-Glove Setup", 0.0, 25.0),
    "hotspot_boost": ("High-Speed Unlimited Data + 25GB Hotspot Boost", 20.0, 0.0),
    "biz_line": ("Virtual Office Second Business Line + Call Routing", 15.0, 0.0),
    "global_pass": ("International Calling & Global Roaming Pass (120+ Countries)", 15.0, 0.0),
    "device_shield": ("Device Protection & Next-Day Replacement Shield", 12.0, 0.0),
    "crew_pack": ("Crew / Family Multi-Line Office Pack (3+ Lines)", 39.0, 0.0),
}


def get_live_url():
    if os.path.exists(URL_FILE):
        with open(URL_FILE, "r", encoding="utf-8") as f:
            u = f.read().strip()
            if u:
                return u
    return "http://127.0.0.1:8788"


def build_payment_buttons(due_now_amount, lead_id):
    if due_now_amount <= 0:
        return ""
    amt_str = f"{due_now_amount:.2f}"
    cashapp = get_setting("cashapp_handle", "").strip().lstrip("$")
    paypal = get_setting("paypal_handle", "").strip()
    echeck_note = get_setting("echeck_instructions", "").strip()

    btns = []
    if cashapp:
        ca_url = f"https://cash.app/${urllib.parse.quote(cashapp)}/{amt_str}"
        btns.append(
            f'<a href="{html.escape(ca_url)}" target="_blank" rel="noopener" '
            f'style="display:inline-block;padding:10px 15px;margin:4px 6px 0 0;background:#00d632;color:#052e16;font-weight:800;border-radius:8px;text-decoration:none;">'
            f'Pay ${amt_str} via Cash App (${html.escape(cashapp)}) &rarr;</a>'
        )
    if paypal:
        if paypal.startswith("http://") or paypal.startswith("https://"):
            pp_url = f"{paypal.rstrip('/')}/{amt_str}"
        else:
            pp_url = f"https://paypal.me/{urllib.parse.quote(paypal)}/{amt_str}"
        btns.append(
            f'<a href="{html.escape(pp_url)}" target="_blank" rel="noopener" '
            f'style="display:inline-block;padding:10px 15px;margin:4px 6px 0 0;background:#3b82f6;color:#fff;font-weight:800;border-radius:8px;text-decoration:none;">'
            f'Pay ${amt_str} via PayPal &rarr;</a>'
        )
    if not btns:
        btns.append(
            '<span style="display:inline-block;margin-top:6px;font-size:0.84rem;color:#fde68a;">'
            'Owner Tip: Sign in to Owner Office (PIN 7171) to save your Cash App $cashtag or PayPal link for 1-tap payment buttons here.</span>'
        )
    if echeck_note:
        btns.append(
            f'<div style="margin-top:6px;font-size:0.82rem;color:#d1fae5;">eCheck Option (Ref #COOP-{lead_id}): {html.escape(echeck_note)}</div>'
        )
    return '<div style="margin-top:10px;">' + "".join(btns) + "</div>"


def render_page(session=None, flash_msg="", partner_cta_url="", payment_html=""):
    conn = get_db()
    ads = conn.execute("SELECT * FROM sponsor_ads WHERE status = 'Active' ORDER BY monthly_fee DESC, id ASC").fetchall()

    is_owner = bool(session and session.get("role") == "owner")
    is_member = bool(session and session.get("role") == "member")
    member_id = session.get("user_id") if is_member else None

    member_bookings = []
    member_record = None
    if is_member and member_id:
        member_record = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        member_bookings = conn.execute(
            "SELECT * FROM office_leads WHERE member_id = ? OR contact_info = ? ORDER BY id DESC",
            (member_id, member_record["login_id"] if member_record else ""),
        ).fetchall()

    leads = []
    totals = {"total_clients": 0, "paid_mrr": 0.0, "paid_onetime": 0.0, "free_cpa_total": 0.0, "free_ad_mrr": 0.0}
    sponsor_mrr = 0.0
    if is_owner:
        leads = conn.execute("SELECT * FROM office_leads ORDER BY id DESC LIMIT 50").fetchall()
        totals = conn.execute("""
            SELECT
                COUNT(*) AS total_clients,
                COALESCE(SUM(monthly_revenue), 0) AS paid_mrr,
                COALESCE(SUM(one_time_revenue), 0) AS paid_onetime,
                COALESCE(SUM(free_tier_cpa_rev), 0) AS free_cpa_total,
                COALESCE(SUM(free_tier_ad_mrr), 0) AS free_ad_mrr
            FROM office_leads
        """).fetchone()
        ad_rev_row = conn.execute("SELECT COALESCE(SUM(monthly_fee), 0) AS sponsor_mrr FROM sponsor_ads WHERE status = 'Active'").fetchone()
        sponsor_mrr = ad_rev_row["sponsor_mrr"]

    conn.close()

    partner_url = get_setting("partner_redirect_url", "")
    cpa_rate = float(get_setting("cpa_bounty_amount", str(DEFAULT_CPA_BOUNTY)) or DEFAULT_CPA_BOUNTY)
    cashapp_val = get_setting("cashapp_handle", "")
    paypal_val = get_setting("paypal_handle", "")
    echeck_val = get_setting("echeck_instructions", "")

    raw_live_url = get_live_url()
    live_url = html.escape(raw_live_url)

    cta_html = ""
    if partner_cta_url:
        safe_cta = html.escape(partner_cta_url)
        cta_html = f"""
        <div style="margin-top:10px;">
          <a href="{safe_cta}" target="_blank" rel="noopener"
             style="display:inline-block;padding:10px 16px;background:#f59e0b;color:#111827;font-weight:800;border-radius:8px;text-decoration:none;">
             Complete Final Carrier / Partner Activation Step &rarr;
          </a>
        </div>
        """

    flash_html = (
        f'<div class="flash">{html.escape(flash_msg)}{payment_html}{cta_html}</div>'
        if flash_msg
        else ""
    )

    if is_owner:
        auth_status_html = """
        <div class="auth-pill owner-pill">
          <strong>Owner Front-Desk Signed In</strong> &bull; <a href="/logout" style="color:#fde68a;">Sign Out</a>
        </div>
        """
    elif is_member and member_record:
        auth_status_html = f"""
        <div class="auth-pill member-pill">
          <strong>Signed In: {html.escape(member_record['full_name'])}</strong> ({html.escape(member_record['login_id'])}) &bull; <a href="/logout" style="color:#bbf7d0;">Sign Out</a>
        </div>
        """
    else:
        auth_status_html = """
        <div class="auth-pill">
          <a href="#signin-box" style="color:#38bdf8;font-weight:700;text-decoration:none;">Member Sign In / Create Account</a> &bull;
          <a href="#owner-box" style="color:#f59e0b;font-weight:700;text-decoration:none;">Owner Office Login</a>
        </div>
        """

    ads_cards_html = ""
    for a in ads:
        badge_txt = "SPONSORED PARTNER" if a["monthly_fee"] > 0 else "COOP ENTERPRISE"
        ads_cards_html += f"""
        <div class="ad-card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="ad-badge">{badge_txt}</span>
            <small style="color:#94a3b8;">{html.escape(a['placement_tier'])}</small>
          </div>
          <h4 style="margin:6px 0 4px;color:#f8fafc;">{html.escape(a['company_name'])} — {html.escape(a['headline'])}</h4>
          <p style="margin:0 0 8px;font-size:0.84rem;color:#cbd5e1;">{html.escape(a['offer_text'])}</p>
          <a href="/ad-click?id={a['id']}" class="ad-link">Explore / Book Now &rarr;</a>
        </div>
        """

    member_dashboard_html = ""
    if is_member and member_record:
        m_rows = ""
        for b in member_bookings:
            m_rows += f"""
            <tr>
              <td>#{b['id']}</td>
              <td>{html.escape(b['service_lane'] or 'Free Phone Service')}</td>
              <td>{html.escape(b['plan_tier'])}<br><small>{html.escape(b['selected_extras'] or 'Core Only')}</small></td>
              <td>${b['monthly_revenue']:.2f}/mo (+${b['one_time_revenue']:.2f} setup)</td>
              <td><span class="badge">{html.escape(b['status'])}</span></td>
            </tr>
            """
        if not m_rows:
            m_rows = '<tr><td colspan="5" style="color:#94a3b8;">No active lines or bookings yet — claim your $0 Free Phone below!</td></tr>'

        member_dashboard_html = f"""
        <div class="card" style="border-color:#10b981;">
          <h2>My Coop Free Phone &amp; Virtual Office Account</h2>
          <p style="margin:0 0 10px;font-size:0.9rem;color:#d1fae5;">
            Account ID: <strong>{html.escape(member_record['login_id'])}</strong> &bull;
            Region: <strong>{html.escape(member_record['country_region'])}</strong> &bull;
            Line Status: <strong>{html.escape(member_record['phone_number_assigned'])}</strong>
          </p>
          <div style="overflow-x:auto;">
            <table>
              <thead><tr><th>Ref</th><th>Service</th><th>Plan &amp; Extras</th><th>Billing</th><th>Status</th></tr></thead>
              <tbody>{m_rows}</tbody>
            </table>
          </div>
        </div>
        """

    owner_section_html = ""
    if is_owner:
        total_mrr = totals["paid_mrr"] + totals["free_ad_mrr"] + sponsor_mrr
        total_upfront = totals["paid_onetime"] + totals["free_cpa_total"]
        rows_html = ""
        for r in leads:
            cpa_v = r["free_tier_cpa_rev"] if r["free_tier_cpa_rev"] is not None else cpa_rate
            ad_v = r["free_tier_ad_mrr"] if r["free_tier_ad_mrr"] is not None else DEFAULT_MONTHLY_AD_REV
            row_mrr = r["monthly_revenue"] + ad_v
            row_upfront = r["one_time_revenue"] + cpa_v
            lane = r["service_lane"] or "Free Phone Service"
            rows_html += f"""
            <tr>
                <td>#{r['id']}</td>
                <td><strong>{html.escape(r['full_name'])}</strong><br><small>{html.escape(r['contact_info'])}</small></td>
                <td>{html.escape(lane)}<br><small>{html.escape(r['country_region'])}</small></td>
                <td>{html.escape(r['plan_tier'])}<br><small>{html.escape(r['selected_extras'] or 'Core Only')}</small></td>
                <td><strong>${row_mrr:.2f}/mo</strong><br><small>Paid: ${r['monthly_revenue']:.2f} + Free-Tier: ${ad_v:.2f}</small></td>
                <td><strong>+${row_upfront:.2f}</strong><br><small>Setup: ${r['one_time_revenue']:.2f} + CPA: ${cpa_v:.2f}</small></td>
                <td><span class="badge">{html.escape(r['status'])}</span></td>
            </tr>
            """
        if not rows_html:
            rows_html = '<tr><td colspan="7" style="text-align:center;color:#94a3b8;">No intakes yet.</td></tr>'

        owner_section_html = f"""
        <div class="kpis">
          <div class="kpi"><span>Total Active Clients</span><strong>{totals['total_clients']}</strong><small>CPA Bounty: ${cpa_rate:.2f}/signup</small></div>
          <div class="kpi"><span>Total Monthly MRR</span><strong>${total_mrr:.2f}/mo</strong><small>Phone: ${totals['paid_mrr'] + totals['free_ad_mrr']:.2f} + Ads: ${sponsor_mrr:.2f}</small></div>
          <div class="kpi"><span>Upfront &amp; Bounty Cash</span><strong>${total_upfront:.2f}</strong><small>CPA: ${totals['free_cpa_total']:.2f} + Setup: ${totals['paid_onetime']:.2f}</small></div>
          <div class="kpi"><span>Owner Settlement</span><strong style="font-size:1.05rem;color:#38bdf8;">Cash App • PayPal • eCheck</strong><small>Direct payout routing</small></div>
        </div>

        <div class="card" style="border-color:#f59e0b;">
          <h2>Owner Back-Office: Settlement Rails, Partner Payout Link &amp; Security PIN</h2>
          <form method="POST" action="/settings">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;">
              <div>
                <label>Cash App $Cashtag</label>
                <input type="text" name="cashapp_handle" value="{html.escape(cashapp_val)}" placeholder="$YourCashtag">
              </div>
              <div>
                <label>PayPal.me Handle or Link</label>
                <input type="text" name="paypal_handle" value="{html.escape(paypal_val)}" placeholder="YourPayPalHandle">
              </div>
              <div>
                <label>CPA Bounty per Free Activation ($)</label>
                <input type="number" step="0.50" name="cpa_bounty_amount" value="{cpa_rate:.2f}">
              </div>
              <div>
                <label>Change Owner Front-Desk PIN (Optional)</label>
                <input type="password" name="new_owner_pin" placeholder="Leave blank to keep current PIN">
              </div>
            </div>
            <label>eCheck Settlement Instructions</label>
            <input type="text" name="echeck_instructions" value="{html.escape(echeck_val)}">
            <label>Carrier / Affiliate Free-Phone Activation URL</label>
            <input type="url" name="partner_redirect_url" value="{html.escape(partner_url)}" placeholder="https://your-partner-link.com/apply?ref=coop">
            <button class="btn btn-gold" type="submit">Save Owner Payout Settings</button>
          </form>
        </div>

        <div class="card">
          <h2>Owner Front-Desk Revenue &amp; Client Ledger</h2>
          <div style="overflow-x:auto;">
            <table>
              <thead><tr><th>ID</th><th>Client</th><th>Business / Region</th><th>Plan &amp; Extras</th><th>Monthly MRR</th><th>Upfront / CPA</th><th>Status</th></tr></thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
        </div>
        """

    prefill_name = html.escape(member_record["full_name"]) if member_record else ""
    prefill_contact = html.escape(member_record["login_id"]) if member_record else ""
    prefill_region = html.escape(member_record["country_region"]) if member_record else "United States"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Coop Virtual Office, Global Free Phone &amp; Music Lounge</title>
<style>
  :root {{ --bg:#090d16; --panel:#111827; --border:#1f2937; --accent:#10b981; --accent2:#3b82f6; --gold:#f59e0b; --purple:#8b5cf6; --text:#f3f4f6; --muted:#9ca3af; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; padding-bottom:84px; }}
  .wrap {{ max-width:1160px; margin:0 auto; padding:18px; }}
  .topbar {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; background:linear-gradient(135deg,#0f172a,#1e1b4b); border:1px solid #312e81; border-radius:14px; padding:18px 22px; margin-bottom:16px; gap:12px; }}
  .topbar h1 {{ margin:0; font-size:1.35rem; }}
  .topbar p {{ margin:4px 0 0; color:#c7d2fe; font-size:0.9rem; }}
  .auth-pill {{ background:#0f172a; border:1px solid #334155; padding:8px 14px; border-radius:999px; font-size:0.84rem; }}
  .owner-pill {{ border-color:#f59e0b; color:#fef3c7; }}
  .member-pill {{ border-color:#10b981; color:#d1fae5; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin-bottom:18px; }}
  .kpi {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px 16px; }}
  .kpi span {{ font-size:0.75rem; text-transform:uppercase; color:var(--muted); letter-spacing:0.04em; }}
  .kpi strong {{ display:block; font-size:1.42rem; color:var(--accent); margin-top:4px; }}
  .kpi small {{ color:var(--muted); font-size:0.78rem; }}
  .grid {{ display:grid; grid-template-columns:1.15fr 0.85fr; gap:18px; }}
  @media (max-width:840px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:18px; margin-bottom:18px; }}
  .card h2 {{ margin:0 0 10px; font-size:1.1rem; border-bottom:1px solid var(--border); padding-bottom:8px; }}
  label {{ display:block; font-size:0.85rem; color:var(--muted); margin:10px 0 4px; }}
  input[type=text], input[type=password], input[type=url], input[type=number], select {{ width:100%; padding:10px 12px; border-radius:8px; border:1px solid #374151; background:#0f172a; color:var(--text); font-size:0.94rem; }}
  .addon {{ display:flex; align-items:flex-start; gap:10px; padding:10px; margin:8px 0; background:#0f172a; border:1px solid #1f2937; border-radius:10px; }}
  .addon input {{ margin-top:4px; transform:scale(1.15); }}
  .price-tag {{ float:right; color:var(--accent); font-weight:700; font-size:0.88rem; }}
  .btn {{ display:inline-block; width:100%; margin-top:14px; padding:12px; border:none; border-radius:10px; background:var(--accent); color:#052e16; font-weight:700; font-size:1rem; cursor:pointer; }}
  .btn-blue {{ background:var(--accent2); color:#fff; }}
  .btn-gold {{ background:var(--gold); color:#111827; }}
  .btn-purple {{ background:var(--purple); color:#fff; }}
  .flash {{ background:#064e3b; border:1px solid #10b981; color:#ecfdf5; padding:14px 16px; border-radius:10px; margin-bottom:16px; font-weight:600; }}
  table {{ width:100%; border-collapse:collapse; font-size:0.86rem; }}
  th, td {{ padding:10px 8px; border-bottom:1px solid var(--border); text-align:left; }}
  th {{ color:var(--muted); font-weight:600; }}
  .badge {{ display:inline-block; padding:3px 8px; border-radius:999px; background:#1e3a8a; color:#dbeafe; font-size:0.78rem; }}
  .ad-card {{ background:#0f172a; border:1px solid #1e3a8a; border-radius:10px; padding:12px; margin-bottom:10px; }}
  .ad-badge {{ background:#1d4ed8; color:#dbeafe; font-size:0.7rem; font-weight:700; padding:2px 7px; border-radius:5px; }}
  .ad-link {{ color:#38bdf8; font-weight:700; font-size:0.84rem; text-decoration:none; }}
  .services-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:10px; margin-bottom:18px; }}
  .svc-box {{ background:#111827; border:1px solid #1f2937; border-radius:12px; padding:12px 14px; }}
  .svc-box h3 {{ margin:0 0 4px; font-size:0.96rem; color:#38bdf8; }}
  .svc-box p {{ margin:0; font-size:0.82rem; color:var(--muted); }}
  .promo-box {{ background:#0f172a; border:1px dashed #3b82f6; border-radius:10px; padding:10px 12px; font-size:0.83rem; white-space:pre-wrap; margin-top:6px; margin-bottom:10px; }}
  .music-bar {{
    position:fixed; bottom:0; left:0; right:0; background:linear-gradient(90deg,#0f172a,#1e1b4b);
    border-top:1px solid #4338ca; padding:10px 18px; display:flex; flex-wrap:wrap;
    justify-content:space-between; align-items:center; gap:10px; z-index:999;
  }}
  .music-btn {{
    background:#8b5cf6; color:#fff; border:none; border-radius:8px; padding:8px 14px;
    font-weight:700; cursor:pointer; font-size:0.88rem;
  }}
  .music-select {{
    background:#0f172a; color:#f3f4f6; border:1px solid #4338ca; border-radius:8px;
    padding:7px 10px; font-size:0.85rem; width:auto;
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <h1>Coop Virtual Office • Global Free Phone Service • Music Lounge</h1>
      <p>$0/mo Free Core Phone + Paid Pro Office Extras • Company Ad Network • Play Music As You Go</p>
    </div>
    <div>
      {auth_status_html}
    </div>
  </div>

  {flash_html}
  {member_dashboard_html}
  {owner_section_html}

  <div class="services-grid">
    <div class="svc-box">
      <h3>1. Coop Free Phone Service</h3>
      <p>$0/mo Core Smartphone + Talk/Text/Data + 1-on-1 setup, plus optional Hotspot, 2nd Business Line &amp; Global Roaming.</p>
    </div>
    <div class="svc-box">
      <h3>2. Cooper's Construction</h3>
      <p>Dallas / DFW residential &amp; commercial remodeling, demolition, plumbing &amp; aesthetic repairs — request a quote below.</p>
    </div>
    <div class="svc-box">
      <h3>3. Coop Sounds &amp; Studio Slots</h3>
      <p>All-Genre Music Hub (R&amp;B/Soul, Pop, Country/Americana), podcasting, video &amp; show booking windows.</p>
    </div>
    <div class="svc-box">
      <h3>4. Kitchen, Office &amp; Tech Systems</h3>
      <p>Group kitchen/prep slots, independent office spaces &amp; custom local-first Python/SQLite automation builds.</p>
    </div>
  </div>

  <div class="grid">
    <div>
      <div class="card" id="book">
        <h2>1. Claim Free Phone ($0 Core) or Book Any Coop Service</h2>
        <form method="POST" action="/enroll">
          <label>Select Service / Business Division *</label>
          <select name="service_lane">
            <option value="Coop Free Phone Service ($0 Core + Extras)">Coop Free Phone Service ($0 Core + Pro Extras)</option>
            <option value="Cooper's Construction & Remodeling">Cooper's Construction &amp; Remodeling (Estimate / Project)</option>
            <option value="Coop Sounds Studio / Podcast / Show Slot">Coop Sounds Studio / Podcast / Show Slot</option>
            <option value="Group Kitchen / Prep / Food Slot">Group Kitchen / Prep / Food Slot</option>
            <option value="Independent Office Space / Local-First Tech Setup">Independent Office Space / Local-First Python &amp; SQLite Setup</option>
          </select>

          <label>Full Name or Company / Crew Lead *</label>
          <input type="text" name="full_name" required value="{prefill_name}" placeholder="e.g., Jordan Taylor">

          <label>Phone, WhatsApp, or Email *</label>
          <input type="text" name="contact_info" required value="{prefill_contact}" placeholder="e.g., +1 214-555-0199 or name@email.com">

          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
            <div>
              <label>Country / City / Region</label>
              <input type="text" name="country_region" value="{prefill_region}">
            </div>
            <div>
              <label>Account Type</label>
              <select name="account_type">
                <option value="Individual ($0 Free Core)">Individual ($0 Free Core)</option>
                <option value="Business / Commercial">Business / Commercial</option>
                <option value="Crew / Family Group">Crew / Family Group</option>
              </select>
            </div>
          </div>

          <label>Optional Paid Phone &amp; Office Upgrades (Leave unchecked for $0 Core)</label>
          <div class="addon"><input type="checkbox" name="extras" value="express_setup" id="ex1"><label for="ex1" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$25 one-time</span><strong>Priority Express Activation &amp; White-Glove Setup</strong></label></div>
          <div class="addon"><input type="checkbox" name="extras" value="hotspot_boost" id="ex2"><label for="ex2" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$20/mo</span><strong>High-Speed Unlimited Data + 25GB Hotspot Boost</strong></label></div>
          <div class="addon"><input type="checkbox" name="extras" value="biz_line" id="ex3"><label for="ex3" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$15/mo</span><strong>Virtual Office Second Business Line + Call Routing</strong></label></div>
          <div class="addon"><input type="checkbox" name="extras" value="global_pass" id="ex4"><label for="ex4" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$15/mo</span><strong>International Calling &amp; Global Roaming Pass (120+ Countries)</strong></label></div>
          <div class="addon"><input type="checkbox" name="extras" value="device_shield" id="ex5"><label for="ex5" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$12/mo</span><strong>Device Protection &amp; Next-Day Replacement Shield</strong></label></div>
          <div class="addon"><input type="checkbox" name="extras" value="crew_pack" id="ex6"><label for="ex6" style="margin:0;color:var(--text);width:100%;"><span class="price-tag">$39/mo</span><strong>Crew / Family Multi-Line Office Pack (3+ Lines)</strong></label></div>

          <label>Create Member Sign-In Password / PIN (Optional — lets you sign in anytime to manage your phone)</label>
          <input type="password" name="member_password" placeholder="Optional: set a password or 4-digit PIN to create your Member Account">

          <label>Preferred Payment Method (Only needed for Paid Extras or Deposits)</label>
          <select name="payment_method">
            <option value="None ($0 Free Tier — CPA + Offer Wall Active)">None — $0 Free Core Tier</option>
            <option value="Cash App">Cash App (Instant Direct Settlement)</option>
            <option value="PayPal">PayPal (Global &amp; Domestic)</option>
            <option value="eCheck">Electronic Check (eCheck)</option>
          </select>

          <label>Notes / Porting Info / Preferred Window</label>
          <input type="text" name="notes" placeholder="Optional: remodeling scope, studio genre, or carrier porting info">
          <button class="btn" type="submit">Submit &amp; Lock Your Window</button>
        </form>
      </div>
    </div>

    <div>
      <div class="card" id="signin-box">
        <h2>2. Free Phone &amp; Virtual Office Member Sign-In</h2>
        <form method="POST" action="/member-login">
          <label>Phone Number, WhatsApp, or Email *</label>
          <input type="text" name="login_id" required placeholder="Enter your registered phone or email">
          <label>Password or PIN *</label>
          <input type="password" name="password" required placeholder="Enter your password or PIN">
          <button class="btn btn-blue" type="submit">Sign In to My Phone &amp; Office Account</button>
        </form>
      </div>

      <div class="card">
        <h2>3. Featured Sponsors &amp; Coop Businesses (Live Ad Network)</h2>
        {ads_cards_html}
        <details style="margin-top:10px;">
          <summary style="cursor:pointer;color:#f59e0b;font-weight:700;font-size:0.9rem;">+ Advertise Your Company Here (Paid Sponsor Slot)</summary>
          <form method="POST" action="/add-ad" style="margin-top:8px;">
            <label>Company / Brand Name *</label>
            <input type="text" name="company_name" required placeholder="e.g., Metro Auto Supply">
            <label>Ad Headline *</label>
            <input type="text" name="headline" required placeholder="e.g., 20% Off Fleet Service">
            <label>Offer Description *</label>
            <input type="text" name="offer_text" required placeholder="Short offer shown to all Free Phone & Office users">
            <label>Destination Link *</label>
            <input type="url" name="target_url" required placeholder="https://sponsor-website.com">
            <label>Ad Placement Tier</label>
            <select name="placement_tier">
              <option value="Starter Spotlight ($49/mo)|49">Starter Spotlight — $49/mo</option>
              <option value="Featured Banner ($99/mo)|99">Featured Banner — $99/mo</option>
              <option value="Global Takeover ($249/mo)|249">Global Portal + Audio Shoutout — $249/mo</option>
            </select>
            <button class="btn btn-purple" type="submit">Publish Company Ad &amp; Proceed to Payment</button>
          </form>
        </details>
      </div>

      <div class="card" id="owner-box">
        <h2>4. Owner Front-Desk Sign-In (Private Ledger &amp; Payouts)</h2>
        <p style="font-size:0.82rem;color:var(--muted);margin-top:0;">
          Sign in with your Owner PIN (default: <code>7171</code>) to view your live revenue ledger, client list, and payout settings.
        </p>
        <form method="POST" action="/owner-login">
          <label>Owner Front-Desk PIN *</label>
          <input type="password" name="owner_pin" required placeholder="Enter Owner PIN">
          <button class="btn btn-gold" type="submit">Unlock Owner Back-Office</button>
        </form>
      </div>

      <div class="card">
        <h2>5. Worldwide Share Copy</h2>
        <div class="promo-box">Free Smartphone + Talk, Text & Data ($0/mo core) with 1-on-1 setup! Listen to music while you browse, sign in to manage your line, or advertise your business worldwide: {live_url}?utm_source=x&utm_medium=social&utm_campaign=global_hub</div>
      </div>
    </div>
  </div>
</div>

<div class="music-bar">
  <div style="display:flex;align-items:center;gap:10px;">
    <button class="music-btn" id="playToggle" onclick="toggleCoopRadio()">&#9654; Play Coop Sounds Lounge</button>
    <select class="music-select" id="vibeSelect" onchange="changeVibe()">
      <option value="rnb">R&amp;B / Soul Warm Groove</option>
      <option value="pop">Upbeat Pop / Studio Pulse</option>
      <option value="country">Americana / Chill Acoustic</option>
    </select>
  </div>
  <div style="font-size:0.82rem;color:#c7d2fe;" id="musicStatus">
    Coop Sounds Radio Ready — Tap Play to enjoy music as you browse!
  </div>
</div>

<script>
let audioCtx = null;
let isPlaying = false;
let stepTimer = null;
let stepIndex = 0;

const VIBES = {{
  rnb: {{ tempo: 460, chords: [[261.63, 329.63, 392.00, 493.88], [220.00, 261.63, 329.63, 392.00], [174.61, 220.00, 261.63, 329.63], [196.00, 246.94, 293.66, 349.23]] }},
  pop: {{ tempo: 360, chords: [[261.63, 329.63, 392.00], [196.00, 246.94, 392.00], [220.00, 261.63, 329.63], [174.61, 220.00, 261.63]] }},
  country: {{ tempo: 420, chords: [[196.00, 246.94, 293.66], [261.63, 329.63, 392.00], [293.66, 369.99, 440.00], [196.00, 246.94, 293.66]] }}
}};

function playChord(freqs, durationSec) {{
  if (!audioCtx) return;
  const now = audioCtx.currentTime;
  freqs.forEach((f) => {{
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(f, now);
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.exponentialRampToValueAtTime(0.045, now + 0.08);
    gain.gain.exponentialRampToValueAtTime(0.0008, now + durationSec);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + durationSec);
  }});
}}

function startLoop() {{
  const vibeKey = document.getElementById("vibeSelect").value;
  const vibe = VIBES[vibeKey] || VIBES.rnb;
  if (stepTimer) clearInterval(stepTimer);
  const tick = () => {{
    const chord = vibe.chords[stepIndex % vibe.chords.length];
    playChord(chord, (vibe.tempo / 1000) * 1.8);
    stepIndex++;
  }};
  tick();
  stepTimer = setInterval(tick, vibe.tempo * 2);
}}

function toggleCoopRadio() {{
  const btn = document.getElementById("playToggle");
  const status = document.getElementById("musicStatus");
  if (!isPlaying) {{
    if (!audioCtx) {{
      const Ctx = window.AudioContext || window.webkitAudioContext;
      audioCtx = new Ctx();
    }}
    if (audioCtx.state === "suspended") audioCtx.resume();
    isPlaying = true;
    btn.innerHTML = "&#9724; Pause Music";
    status.textContent = "Now Playing: Coop Sounds Live Lounge Groove";
    startLoop();
  }} else {{
    isPlaying = false;
    if (stepTimer) clearInterval(stepTimer);
    btn.innerHTML = "&#9654; Play Coop Sounds Lounge";
    status.textContent = "Coop Sounds Paused";
  }}
}}

function changeVibe() {{
  if (isPlaying) startLoop();
}}
</script>
</body>
</html>"""


class CoopOfficeHandler(BaseHTTPRequestHandler):
    def _get_session(self):
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return None
        c = cookies.SimpleCookie()
        c.load(raw_cookie)
        if "coop_sid" in c:
            sid = c["coop_sid"].value
            return SESSIONS.get(sid)
        return None

    
# --- COOP 50 STARS POPUP WIDGET ---
def _coop_50_stars_popup_html():
    import sqlite3, json
    db_p = os.path.expanduser("~/coop/coop_publishing.sqlite3")
    stars = []
    if os.path.exists(db_p):
        try:
            conn = sqlite3.connect(db_p)
            cur = conn.cursor()
            tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            if "coop_stars" in tables:
                cols = [r[1] for r in cur.execute("PRAGMA table_info(coop_stars)").fetchall()]
                rows = cur.execute("SELECT * FROM coop_stars LIMIT 50").fetchall()
                for idx, r in enumerate(rows, 1):
                    d = dict(zip(cols, r))
                    name = d.get("star_name") or d.get("name") or d.get("title") or d.get("slug") or f"Star #{idx}"
                    url = d.get("url") or d.get("destination_url") or d.get("target_url") or ""
                    status = d.get("status") or "ACTIVE"
                    stars.append({"id": idx, "name": str(name), "url": str(url), "status": str(status)})
            conn.close()
        except Exception as e:
            stars = [{"id": 1, "name": f"50 Stars Ledger ({e})", "url": "", "status": "CHECK"}]
    if not stars:
        stars = [{"id": i, "name": f"Coop Star #{i:02d}", "url": "", "status": "READY"} for i in range(1, 51)]
    stars_json = json.dumps(stars)
    return f"""
<div id="coop-stars-pill" onclick="coopShowStarPopup(true)" style="position:fixed;bottom:16px;right:16px;z-index:99998;background:#111827;color:#facc15;border:1px solid #facc15;padding:10px 14px;border-radius:999px;font-family:sans-serif;font-weight:700;font-size:13px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,0.4);">
  ⭐ 50 Stars ({len(stars)})
</div>
<div id="coop-stars-modal" style="display:none;position:fixed;bottom:64px;right:16px;width:330px;max-width:92vw;z-index:99999;background:#0f172a;color:#f8fafc;border:2px solid #facc15;border-radius:14px;padding:16px;font-family:sans-serif;box-shadow:0 10px 30px rgba(0,0,0,0.65);">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <span style="color:#facc15;font-weight:800;font-size:14px;">⭐ COOP 50 STARS SPOTLIGHT</span>
    <button onclick="coopCloseStarPopup()" style="background:transparent;border:none;color:#94a3b8;font-size:18px;cursor:pointer;">✕</button>
  </div>
  <div id="coop-star-body" style="font-size:14px;line-height:1.4;margin-bottom:12px;"></div>
  <div style="display:flex;gap:8px;justify-content:space-between;">
    <button onclick="coopNextStar()" style="flex:1;background:#facc15;color:#0f172a;border:none;padding:8px 10px;border-radius:8px;font-weight:700;cursor:pointer;">Next Star ➔</button>
    <button onclick="coopCloseStarPopup()" style="background:#1e293b;color:#e2e8f0;border:1px solid #334155;padding:8px 12px;border-radius:8px;cursor:pointer;">Hide (30m)</button>
  </div>
</div>
<script>
(function(){{
  const STARS = {stars_json};
  const INTERVAL_MS = 30 * 60 * 1000;
  function renderStar(idx) {{
    const s = STARS[idx % STARS.length];
    const link = s.url ? `<div style="margin-top:6px;"><a href="${{s.url}}" target="_blank" style="color:#38bdf8;text-decoration:underline;word-break:break-all;">${{s.url}}</a></div>` : "";
    document.getElementById("coop-star-body").innerHTML =
      `<div style="font-size:12px;color:#94a3b8;">Star ${{(idx % STARS.length) + 1}} of ${{STARS.length}} • ${{s.status}}</div>` +
      `<div style="font-size:16px;font-weight:700;color:#fff;margin-top:4px;">${{s.name}}</div>` + link;
  }}
  window.coopShowStarPopup = function(force) {{
    const now = Date.now();
    const last = parseInt(localStorage.getItem("coop_star_last_ts") || "0", 10);
    let idx = parseInt(localStorage.getItem("coop_star_idx") || "0", 10);
    if (force || !last || (now - last) >= INTERVAL_MS) {{
      if (last && !force) idx = (idx + 1) % STARS.length;
      localStorage.setItem("coop_star_idx", String(idx));
      localStorage.setItem("coop_star_last_ts", String(now));
      renderStar(idx);
      document.getElementById("coop-stars-modal").style.display = "block";
    }}
  }};
  window.coopNextStar = function() {{
    let idx = (parseInt(localStorage.getItem("coop_star_idx") || "0", 10) + 1) % STARS.length;
    localStorage.setItem("coop_star_idx", String(idx));
    localStorage.setItem("coop_star_last_ts", String(Date.now()));
    renderStar(idx);
    document.getElementById("coop-stars-modal").style.display = "block";
  }};
  window.coopCloseStarPopup = function() {{
    localStorage.setItem("coop_star_last_ts", String(Date.now()));
    document.getElementById("coop-stars-modal").style.display = "none";
  }};
  window.addEventListener("load", function() {{
    coopShowStarPopup(false);
    setInterval(function(){{ coopShowStarPopup(false); }}, 60000);
  }});
}})();
</script>
"""

    def _send_html(self, body, status=200, set_sid=None, clear_sid=False):
        if isinstance(body, str) and "</body>" in body:
            body = body.replace("</body>", _coop_50_stars_popup_html() + "</body>")
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        if set_sid:
            self.send_header("Set-Cookie", f"coop_sid={set_sid}; Path=/; HttpOnly; SameSite=Lax")
        elif clear_sid:
            self.send_header("Set-Cookie", "coop_sid=deleted; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(encoded)

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

    def do_GET(self):
        # --- COOP STARFORGE DOWNLOAD ROUTE ---
        if self.path.startswith("/download/"):
            fname = os.path.basename(self.path.split("?", 1)[0])
            allowed = {"coop-app-001.zip", "coop-app-002.zip", "coop-arcade-001.zip"}
            stage_dir = os.path.expanduser("~/coop_work/coop_all_in_one_stage/starforge-v1")
            fpath = os.path.join(stage_dir, fname)
            if fname in allowed and os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    blob = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("Content-Length", str(len(blob)))
                self.end_headers()
                self.wfile.write(blob)
                return
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Bundle not found")
            return

        parsed = urllib.parse.urlparse(self.path)
        sess = self._get_session()
        if parsed.path == "/health":
            self._send_html("OK", 200)
            return
        if parsed.path == "/logout":
            raw_cookie = self.headers.get("Cookie", "")
            if raw_cookie:
                c = cookies.SimpleCookie()
                c.load(raw_cookie)
                if "coop_sid" in c:
                    SESSIONS.pop(c["coop_sid"].value, None)
            self._send_html(render_page(session=None, flash_msg="Signed out successfully."), clear_sid=True)
            return
        if parsed.path == "/ad-click":
            qs = urllib.parse.parse_qs(parsed.query)
            ad_id = qs.get("id", ["0"])[0]
            conn = get_db()
            row = conn.execute("SELECT target_url FROM sponsor_ads WHERE id = ?", (ad_id,)).fetchone()
            conn.execute("UPDATE sponsor_ads SET clicks = clicks + 1 WHERE id = ?", (ad_id,))
            conn.commit()
            conn.close()
            dest = row["target_url"] if row else "#book"
            if dest.startswith("http://") or dest.startswith("https://"):
                self.send_response(302)
                self.send_header("Location", dest)
                self.end_headers()
                return
            self._send_html(render_page(session=sess, flash_msg="Selected featured Coop service below — fill out your details to lock your window!"))
            return
        clean_path = parsed.path.lstrip("/")
        if clean_path.endswith(".html") and "/" not in clean_path:
            html_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), clean_path)
            if os.path.isfile(html_file):
                with open(html_file, "r", encoding="utf-8") as hf:
                    self._send_html(hf.read())
                return
        self._send_html(render_page(session=sess))

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        sess = self._get_session()
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        form = urllib.parse.parse_qs(raw)

        if parsed.path == "/owner-login":
            pin = (form.get("owner_pin", [""])[0]).strip()
            expected_hash = get_setting("owner_pin_hash", hash_secret(DEFAULT_OWNER_PIN))
            if hash_secret(pin) == expected_hash:
                sid = secrets.token_hex(24)
                new_sess = {"role": "owner", "user_id": None, "name": "Owner"}
                SESSIONS[sid] = new_sess
                self._send_html(
                    render_page(session=new_sess, flash_msg="Owner Back-Office Unlocked!"),
                    set_sid=sid,
                )
            else:
                self._send_html(render_page(session=sess, flash_msg="Invalid Owner PIN. Default is 7171."))
            return

        if parsed.path == "/member-login":
            login_id = (form.get("login_id", [""])[0]).strip().lower()
            pw = (form.get("password", [""])[0]).strip()
            conn = get_db()
            member = conn.execute("SELECT * FROM members WHERE lower(login_id) = ?", (login_id,)).fetchone()
            conn.close()
            if member and member["password_hash"] == hash_secret(pw):
                sid = secrets.token_hex(24)
                new_sess = {"role": "member", "user_id": member["id"], "name": member["full_name"]}
                SESSIONS[sid] = new_sess
                self._send_html(
                    render_page(session=new_sess, flash_msg=f"Signed in as {member['full_name']}!"),
                    set_sid=sid,
                )
            else:
                self._send_html(render_page(session=sess, flash_msg="Member login not found or password incorrect. Claim a free phone with a password/PIN to register."))
            return

        if parsed.path == "/settings":
            if not (sess and sess.get("role") == "owner"):
                self._send_html(render_page(session=sess, flash_msg="Please sign in as Owner first to edit payout settings."))
                return
            new_url = (form.get("partner_redirect_url", [""])[0]).strip()
            new_cpa = (form.get("cpa_bounty_amount", [str(DEFAULT_CPA_BOUNTY)])[0]).strip()
            new_ca = (form.get("cashapp_handle", [""])[0]).strip()
            new_pp = (form.get("paypal_handle", [""])[0]).strip()
            new_ec = (form.get("echeck_instructions", [""])[0]).strip()
            new_pin = (form.get("new_owner_pin", [""])[0]).strip()
            try:
                cpa_val = float(new_cpa)
            except ValueError:
                cpa_val = DEFAULT_CPA_BOUNTY
            set_setting("partner_redirect_url", new_url)
            set_setting("cpa_bounty_amount", f"{cpa_val:.2f}")
            set_setting("cashapp_handle", new_ca)
            set_setting("paypal_handle", new_pp)
            set_setting("echeck_instructions", new_ec)
            if new_pin:
                set_setting("owner_pin_hash", hash_secret(new_pin))
            self._send_html(render_page(session=sess, flash_msg="Saved Owner Payout Settings & Security Configuration!"))
            return

        if parsed.path == "/add-ad":
            company = (form.get("company_name", ["Sponsor"])[0]).strip()
            headline = (form.get("headline", ["Featured Offer"])[0]).strip()
            offer = (form.get("offer_text", [""])[0]).strip()
            target = (form.get("target_url", ["https://example.com"])[0]).strip()
            tier_raw = (form.get("placement_tier", ["Featured Banner ($99/mo)|99"])[0]).strip()
            parts = tier_raw.split("|")
            tier_label = parts[0]
            fee = float(parts[1]) if len(parts) > 1 else 99.0
            conn = get_db()
            conn.execute(
                """INSERT INTO sponsor_ads
                (created_at, company_name, headline, offer_text, target_url, placement_tier, monthly_fee, clicks, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, 'Active')""",
                (datetime.now(timezone.utc).isoformat(), company, headline, offer, target, tier_label, fee),
            )
            conn.commit()
            conn.close()
            pay_btns = build_payment_buttons(fee, "SPONSOR")
            self._send_html(render_page(session=sess, flash_msg=f"Published Sponsor Ad for {company} (${fee:.2f}/mo)!", payment_html=pay_btns))
            return

        if parsed.path != "/enroll":
            self._send_html("Not Found", 404)
            return

        service_lane = (form.get("service_lane", ["Coop Free Phone Service ($0 Core + Extras)"])[0]).strip()
        full_name = (form.get("full_name", ["Guest"])[0]).strip()
        contact_info = (form.get("contact_info", [""])[0]).strip()
        country_region = (form.get("country_region", ["United States"])[0]).strip() or "United States"
        account_type = (form.get("account_type", ["Individual ($0 Free Core)"])[0]).strip()
        payment_method = (form.get("payment_method", ["None ($0 Free Tier — CPA + Offer Wall Active)"])[0]).strip()
        notes = (form.get("notes", [""])[0]).strip()
        member_pw = (form.get("member_password", [""])[0]).strip()
        selected_keys = form.get("extras", [])

        is_phone = "Phone" in service_lane
        cpa_rate = float(get_setting("cpa_bounty_amount", str(DEFAULT_CPA_BOUNTY)) or DEFAULT_CPA_BOUNTY) if is_phone else 0.0
        ad_rev = DEFAULT_MONTHLY_AD_REV if is_phone else 0.0

        mrr, one_time, labels = 0.0, 0.0, []
        for k in selected_keys:
            if k in EXTRAS_CATALOG:
                label, m_fee, o_fee = EXTRAS_CATALOG[k]
                labels.append(label)
                mrr += m_fee
                one_time += o_fee

        due_now = mrr + one_time
        plan_tier = service_lane if not labels else f"{service_lane} + {len(labels)} Extra(s)"

        conn = get_db()
        cur = conn.cursor()

        active_member_id = sess.get("user_id") if (sess and sess.get("role") == "member") else None
        new_sid = None
        if member_pw and contact_info:
            cur.execute(
                """INSERT INTO members (created_at, full_name, login_id, password_hash, country_region, plan_tier)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(login_id) DO UPDATE SET full_name = excluded.full_name, password_hash = excluded.password_hash""",
                (datetime.now(timezone.utc).isoformat(), full_name, contact_info.lower(), hash_secret(member_pw), country_region, plan_tier),
            )
            m_row = cur.execute("SELECT id FROM members WHERE login_id = ?", (contact_info.lower(),)).fetchone()
            if m_row:
                active_member_id = m_row["id"]
                new_sid = secrets.token_hex(24)
                sess = {"role": "member", "user_id": active_member_id, "name": full_name}
                SESSIONS[new_sid] = sess

        cur.execute(
            """INSERT INTO office_leads
            (created_at, member_id, full_name, contact_info, country_region, account_type,
             service_lane, plan_tier, selected_extras, monthly_revenue, one_time_revenue,
             free_tier_cpa_rev, free_tier_ad_mrr, payment_method, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datetime.now(timezone.utc).isoformat(), active_member_id, full_name, contact_info, country_region,
             account_type, service_lane, plan_tier, "; ".join(labels), mrr, one_time,
             cpa_rate, ad_rev, payment_method,
             "Pending Payment" if due_now > 0 else "Booked / Active", notes),
        )
        lead_id = cur.lastrowid
        conn.commit()
        conn.close()

        partner_url = get_setting("partner_redirect_url", "")
        cta_url = ""
        if partner_url and is_phone:
            sep = "&" if "?" in partner_url else "?"
            cta_url = f"{partner_url}{sep}subid=coop_{lead_id}"

        pay_btns = build_payment_buttons(due_now, lead_id)
        acct_msg = " Your Member Account is signed in!" if new_sid else ""
        self._send_html(
            render_page(
                session=sess,
                flash_msg=f"Booked #{lead_id} {full_name} under {service_lane} ({country_region})!{acct_msg}",
                partner_cta_url=cta_url,
                payment_html=pay_btns,
            ),
            set_sid=new_sid,
        )

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    init_db()
    server = HTTPServer(("127.0.0.1", PORT), CoopOfficeHandler)
    print(f"Coop Virtual Office & Sign-In Portal listening on http://127.0.0.1:{PORT}")
    server.serve_forever()
