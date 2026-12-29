import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path.home() / "coop"
OUT_DIR = BASE_DIR / "out"
HTML_PATH = OUT_DIR / "index.html"
FLIGHT_REGISTRY = OUT_DIR / "flight_slots.json"


def load_flights() -> list[dict]:
    if not FLIGHT_REGISTRY.exists():
        return []
    try:
        data = json.loads(FLIGHT_REGISTRY.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_flights(rows: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FLIGHT_REGISTRY.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def add_flight_slot(
    route_or_offer: str,
    partner_name: str,
    payout_model: str,
    terms_detail: str,
    payout_rail: str = "Cash App",
    booking_url: str = "",
) -> dict:
    rows = load_flights()
    entry = {
        "flight_slot_id": f"flt_{len(rows) + 1:03d}",
        "route_or_offer": route_or_offer.strip(),
        "partner_name": partner_name.strip() or "Travel Partner",
        "payout_model": payout_model.strip(),
        "terms_detail": terms_detail.strip(),
        "payout_rail": payout_rail.strip(),
        "booking_url": booking_url.strip(),
        "payout_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_note": "",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    rows.append(entry)
    save_flights(rows)
    return entry


def settle_flight_slot(slot_id: str, rail: str | None = None, note: str = "") -> dict | None:
    rows = load_flights()
    for row in rows:
        if row.get("flight_slot_id") == slot_id.strip():
            row["payout_status"] = "verified_settled"
            if rail:
                row["payout_rail"] = rail.strip()
            row["settled_at"] = datetime.now(timezone.utc).isoformat()
            if note:
                row["settlement_note"] = note.strip()
            save_flights(rows)
            return row
    return None


def sync_flight_html() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html = HTML_PATH.read_text(encoding="utf-8") if HTML_PATH.exists() else "<html><body></body></html>"
    rows = load_flights()
    data_json = json.dumps(rows)

    section = f"""<section id="coop-flight-travel-slots" style="max-width:1100px;margin:24px auto;padding:22px;border-radius:16px;background:#090d16;border:1px solid #38bdf8;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;">
    <div>
      <h2 style="margin:0;font-size:1.3rem;color:#7dd3fc;">Coop Global Flight &amp; Travel Partner Desk</h2>
      <p style="margin:4px 0 0;color:#cbd5e1;font-size:0.9rem;">Tracks upfront setup/retainer deals, CPA/rev-share flight referrals, and verified settlements across Cash App, PayPal, and eCheck.</p>
    </div>
    <span style="padding:5px 11px;border-radius:999px;background:#0c4a6e;color:#7dd3fc;border:1px solid #38bdf8;font-size:0.8rem;font-weight:700;">VERIFIED SETTLEMENT LEDGER</span>
  </div>
  <div id="coop-flight-slot-list" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;"></div>
</section>
<script>
const _coopFlightSlots = {data_json};
function renderCoopFlightSlots() {{
  const el = document.getElementById("coop-flight-slot-list");
  if (!el) return;
  if (!_coopFlightSlots.length) {{
    el.innerHTML = '<div style="padding:14px;border-radius:10px;background:#111827;border:1px dashed #475569;color:#94a3b8;font-size:0.88rem;">No flight slots logged yet. Use <code>flight_slots.py add</code> in Termux to register a deal.</div>';
    return;
  }}
  el.innerHTML = _coopFlightSlots.map(f => `
    <div style="padding:14px;border-radius:12px;background:#111827;border:1px solid #10b981;">
      <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
        <strong style="color:#fef08a;font-size:1rem;">${{f.route_or_offer}}</strong>
        <span style="padding:2px 8px;border-radius:999px;background:#064e3b;color:#6ee7b7;font-size:0.74rem;font-weight:700;">${{f.payout_model}}</span>
      </div>
      <p style="margin:6px 0 4px;color:#cbd5e1;font-size:0.84rem;">Partner: <strong>${{f.partner_name}}</strong> • Rail: <strong>${{f.payout_rail}}</strong></p>
      <p style="margin:0 0 8px;color:#94a3b8;font-size:0.82rem;">Terms: ${{f.terms_detail}}</p>
      <span style="display:inline-block;padding:3px 8px;border-radius:6px;background:#1e293b;color:#e0f2fe;font-size:0.75rem;">Status: ${{f.payout_status}}</span>
    </div>
  `).join("");
}}
renderCoopFlightSlots();
</script>"""

    pattern = r'<section id="coop-flight-travel-slots".*?</section>\s*<script>.*?renderCoopFlightSlots\(\);.*?</script>'
    if re.search(pattern, html, flags=re.S):
        html = re.sub(pattern, section, html, flags=re.S)
    elif "</body>" in html:
        html = html.replace("</body>", section + "\n</body>")
    else:
        html = html + "\n" + section

    HTML_PATH.write_text(html, encoding="utf-8")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "sync":
        sync_flight_html()
        print(f"Synced {len(load_flights())} flight slots into {HTML_PATH}")
        return
    if args[0] == "list":
        print(json.dumps(load_flights(), indent=2))
        return
    if args[0] == "add" and len(args) >= 5:
        _, route_or_offer, partner_name, payout_model, terms_detail = args[:5]
        payout_rail = args[5] if len(args) > 5 else "Cash App"
        booking_url = args[6] if len(args) > 6 else ""
        item = add_flight_slot(route_or_offer, partner_name, payout_model, terms_detail, payout_rail, booking_url)
        sync_flight_html()
        print("Added & synced flight slot:", json.dumps(item, indent=2))
        return
    if args[0] == "settle" and len(args) >= 2:
        slot_id = args[1]
        rail = args[2] if len(args) > 2 else None
        note = args[3] if len(args) > 3 else ""
        updated = settle_flight_slot(slot_id, rail, note)
        if not updated:
            print(f"Flight slot not found: {slot_id}")
            sys.exit(1)
        sync_flight_html()
        print("Settled & synced flight slot:", json.dumps(updated, indent=2))
        return
    print("Usage: flight_slots.py [sync|list|add <route_or_offer> <partner> <model> <terms> [rail] [url]|settle <slot_id> [rail] [note]]")


if __name__ == "__main__":
    main()
