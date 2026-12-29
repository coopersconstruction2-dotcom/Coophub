import html as html_lib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path.home() / "coop/out"
DATA_PATH = OUT_DIR / "travel_desk.json"
HTML_PATH = OUT_DIR / "index.html"

DEFAULT_DATA = {
    "discount_target_pct": 5.0,
    "settlement_rails": ["Cash App", "PayPal", "eCheck"],
    "hotels": [
        {
            "hotel_id": "htl_001",
            "property_name": "DFW Airport & Arlington Value Inn",
            "city": "Arlington / Dallas, TX",
            "public_rate_usd": 120.0,
            "coop_discount_pct": 5.0,
            "coop_rate_usd": 114.0,
            "hotel_ack_status": "pending_hotel_acknowledgment",
            "hotel_contact": "",
            "acknowledged_at": None,
            "payout_rail": "Cash App",
            "payout_status": "awaiting_verified_settlement",
            "settled_at": None,
            "settlement_note": "",
        }
    ],
    "flights": [
        {
            "flight_id": "air_001",
            "route_or_offer": "DFW Global & Domestic Flight Desk",
            "carrier_or_partner": "Partner Flight Desk",
            "fare_tier": "Discount / Compare",
            "payout_rail": "Cash App",
            "payout_status": "awaiting_verified_settlement",
            "settled_at": None,
            "settlement_note": "",
        }
    ],
    "rideshare": [
        {
            "ride_id": "ride_001",
            "service_zone": "Airport, Hotel & City Transfer Desk",
            "partner_name": "Ride-Share Partner Desk",
            "rate_note": "Point-to-point & hotel pickup dispatch",
            "payout_rail": "Cash App",
            "payout_status": "awaiting_verified_settlement",
            "settled_at": None,
            "settlement_note": "",
        }
    ],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_data() -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        DATA_PATH.write_text(json.dumps(DEFAULT_DATA, indent=2), encoding="utf-8")
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def save_data(data: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def sync_portal(data: dict) -> None:
    hotels = data.get("hotels", [])
    flights = data.get("flights", [])
    rides = data.get("rideshare", [])
    target_pct = float(data.get("discount_target_pct", 5.0))

    hotel_rows = "\n".join(
        f"""<div style="padding:12px;border-radius:10px;background:#111827;border:1px solid #1f2937;">
          <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
            <strong style="color:#67e8f9;">{html_lib.escape(h['property_name'])}</strong>
            <span style="font-size:0.76rem;padding:2px 8px;border-radius:999px;background:#083344;color:#67e8f9;">{html_lib.escape(h['hotel_ack_status'])}</span>
          </div>
          <div style="font-size:0.84rem;color:#cbd5e1;margin-top:4px;">
            {html_lib.escape(h['city'])} • Public: <s>${float(h['public_rate_usd']):.2f}</s> → Coop ({float(h['coop_discount_pct']):.1f}% off): <strong style="color:#10b981;">${float(h['coop_rate_usd']):.2f}</strong>
          </div>
          <div style="font-size:0.78rem;color:#94a3b8;margin-top:4px;">
            Rail: {html_lib.escape(h['payout_rail'])} • Settlement: {html_lib.escape(h['payout_status'])}
          </div>
        </div>"""
        for h in hotels
    ) or '<div style="color:#94a3b8;">No hotel listings yet.</div>'

    flight_rows = "\n".join(
        f"""<div style="padding:10px 12px;border-radius:10px;background:#111827;border:1px solid #1f2937;">
          <strong style="color:#f8fafc;">{html_lib.escape(f['route_or_offer'])}</strong>
          <div style="font-size:0.82rem;color:#cbd5e1;margin-top:2px;">{html_lib.escape(f['carrier_or_partner'])} • {html_lib.escape(f['fare_tier'])} • {html_lib.escape(f['payout_rail'])} ({html_lib.escape(f['payout_status'])})</div>
        </div>"""
        for f in flights
    ) or '<div style="color:#94a3b8;">No flight desks yet.</div>'

    ride_rows = "\n".join(
        f"""<div style="padding:10px 12px;border-radius:10px;background:#111827;border:1px solid #1f2937;">
          <strong style="color:#f8fafc;">{html_lib.escape(r['service_zone'])}</strong>
          <div style="font-size:0.82rem;color:#cbd5e1;margin-top:2px;">{html_lib.escape(r['partner_name'])} • {html_lib.escape(r['rate_note'])} • {html_lib.escape(r['payout_rail'])} ({html_lib.escape(r['payout_status'])})</div>
        </div>"""
        for r in rides
    ) or '<div style="color:#94a3b8;">No ride-share desks yet.</div>'

    block = f"""<section id="coop-unified-travel-hub" style="max-width:1100px;margin:24px auto;padding:22px;border-radius:16px;background:#090d16;border:1px solid #06b6d4;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;">
    <div>
      <h2 style="margin:0;font-size:1.32rem;color:#67e8f9;">Coop Travel, Hotel, Flight &amp; Ride-Share Hub</h2>
      <p style="margin:4px 0 0;color:#cbd5e1;font-size:0.9rem;">Priceline-style discount hotel view ({target_pct:.1f}% target discount &amp; hotel acknowledgment tracking), combined with flights, ride-share, and Cash App / PayPal / eCheck rails.</p>
    </div>
    <span style="padding:6px 12px;border-radius:999px;background:#083344;color:#67e8f9;border:1px solid #06b6d4;font-size:0.8rem;font-weight:800;">{len(hotels)} Hotels • {len(flights)} Flights • {len(rides)} Ride-Share</span>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:16px;">
    <input id="coop-trv-origin" type="text" placeholder="Origin / City (e.g. DFW / Arlington)" style="padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
    <input id="coop-trv-dest" type="text" placeholder="Destination / Hotel Area" style="padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
    <input id="coop-trv-date" type="date" style="padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
    <button type="button" onclick="coopBuildTravelBundle()" style="padding:9px 14px;border-radius:10px;border:none;background:#10b981;color:#030712;font-weight:800;cursor:pointer;">Build All-in-One Trip</button>
  </div>
  <div id="coop-trv-bundle-out" style="margin-bottom:16px;padding:12px;border-radius:10px;background:#111827;border:1px solid #1f2937;font-size:0.86rem;color:#e2e8f0;">Enter an origin, destination, and date to generate a combined Hotel + Flight + Ride-Share itinerary &amp; send-out summary.</div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;">
    <div>
      <h3 style="margin:0 0 8px;font-size:1rem;color:#67e8f9;">Discount Hotels &amp; Hotel Acknowledgments</h3>
      <div style="display:grid;gap:10px;">{hotel_rows}</div>
    </div>
    <div style="display:grid;gap:14px;">
      <div>
        <h3 style="margin:0 0 8px;font-size:1rem;color:#f59e0b;">Airline &amp; Flight Desk</h3>
        <div style="display:grid;gap:8px;">{flight_rows}</div>
      </div>
      <div>
        <h3 style="margin:0 0 8px;font-size:1rem;color:#10b981;">Ride-Sharing &amp; Transfer Desk</h3>
        <div style="display:grid;gap:8px;">{ride_rows}</div>
      </div>
    </div>
  </div>
</section>
<script>
window.coopBuildTravelBundle = function() {{
  const o = (document.getElementById("coop-trv-origin").value || "DFW").trim();
  const d = (document.getElementById("coop-trv-dest").value || "Global Hub").trim();
  const dt = document.getElementById("coop-trv-date").value || "Next Available Date";
  const el = document.getElementById("coop-trv-bundle-out");
  if (!el) return;
  el.innerHTML = `<strong>All-in-One Coop Trip Dispatch:</strong> ${html_lib.escape("${o}")} → ${html_lib.escape("${d}")} (${html_lib.escape("${dt}")}) • Includes: 1) Discount Hotel Option (target 5%+ savings &amp; hotel acknowledgment), 2) Flight Desk Option, and 3) Ride-Share Airport/Hotel Transfer • Rails: Cash App / PayPal / eCheck.`;
}};
</script>"""

    existing = HTML_PATH.read_text(encoding="utf-8") if HTML_PATH.exists() else "<!DOCTYPE html><html><body style=\"background:#030712;color:#f8fafc;font-family:sans-serif;\"></body></html>"
    pattern = r"<section id=\"coop-unified-travel-hub\".*?</script>"
    if re.search(pattern, existing, flags=re.S):
        updated = re.sub(pattern, block, existing, flags=re.S)
    elif "</body>" in existing:
        updated = existing.replace("</body>", block + "\n</body>")
    else:
        updated = existing + "\n" + block
    HTML_PATH.write_text(updated, encoding="utf-8")


def add_hotel(name: str, city: str, public_rate: float, discount_pct: float = 5.0, rail: str = "Cash App") -> dict:
    data = load_data()
    hotels = data.setdefault("hotels", [])
    idx = len(hotels) + 1
    coop_rate = round(float(public_rate) * (1.0 - float(discount_pct) / 100.0), 2)
    rec = {
        "hotel_id": f"htl_{idx:03d}",
        "property_name": name.strip(),
        "city": city.strip(),
        "public_rate_usd": round(float(public_rate), 2),
        "coop_discount_pct": round(float(discount_pct), 2),
        "coop_rate_usd": coop_rate,
        "hotel_ack_status": "pending_hotel_acknowledgment",
        "hotel_contact": "",
        "acknowledged_at": None,
        "payout_rail": rail.strip() or "Cash App",
        "payout_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_note": "",
        "created_at": now_iso(),
    }
    hotels.append(rec)
    save_data(data)
    sync_portal(data)
    return rec


def ack_hotel(hotel_id: str, contact: str = "Property Desk") -> dict:
    data = load_data()
    for h in data.get("hotels", []):
        if h.get("hotel_id") == hotel_id.strip():
            h["hotel_ack_status"] = "hotel_acknowledged"
            h["hotel_contact"] = contact.strip() or "Property Desk"
            h["acknowledged_at"] = now_iso()
            save_data(data)
            sync_portal(data)
            return h
    raise SystemExit(f"Hotel ID not found: {hotel_id}")


def add_flight(route: str, partner: str, fare_tier: str = "Discount / Compare", rail: str = "Cash App") -> dict:
    data = load_data()
    flights = data.setdefault("flights", [])
    idx = len(flights) + 1
    rec = {
        "flight_id": f"air_{idx:03d}",
        "route_or_offer": route.strip(),
        "carrier_or_partner": partner.strip(),
        "fare_tier": fare_tier.strip(),
        "payout_rail": rail.strip() or "Cash App",
        "payout_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_note": "",
        "created_at": now_iso(),
    }
    flights.append(rec)
    save_data(data)
    sync_portal(data)
    return rec


def add_rideshare(zone: str, partner: str, rate_note: str = "Point-to-point & airport pickup", rail: str = "Cash App") -> dict:
    data = load_data()
    rides = data.setdefault("rideshare", [])
    idx = len(rides) + 1
    rec = {
        "ride_id": f"ride_{idx:03d}",
        "service_zone": zone.strip(),
        "partner_name": partner.strip(),
        "rate_note": rate_note.strip(),
        "payout_rail": rail.strip() or "Cash App",
        "payout_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_note": "",
        "created_at": now_iso(),
    }
    rides.append(rec)
    save_data(data)
    sync_portal(data)
    return rec


def sendout(recipient: str, channel: str = "Email / Partner Packet") -> Path:
    data = load_data()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    packet = {
        "type": "coop_travel_sendout",
        "recipient": recipient.strip() or "Travel / Hotel Partner",
        "channel": channel.strip(),
        "all_in_one_offer": {
            "hotels": f"{data.get('discount_target_pct', 5.0)}% discount benchmark + direct hotel acknowledgment tracking",
            "flights": "Airline & flight comparison/booking desk",
            "rideshare": "Ride-sharing & airport/hotel transfer desk",
        },
        "settlement_rails": data.get("settlement_rails", ["Cash App", "PayPal", "eCheck"]),
        "settlement_rule": "Only settled upon verified receipt",
        "snapshot_counts": {
            "hotels": len(data.get("hotels", [])),
            "flights": len(data.get("flights", [])),
            "rideshare": len(data.get("rideshare", [])),
        },
        "created_at": now_iso(),
    }
    out_file = OUT_DIR / f"travel_sendout_{stamp}.json"
    out_file.write_text(json.dumps(packet, indent=2), encoding="utf-8")
    return out_file


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "sync":
        data = load_data()
        sync_portal(data)
        print(json.dumps(data, indent=2))
    elif args[0] == "add-hotel" and len(args) >= 4:
        pct = float(args[4]) if len(args) >= 5 else 5.0
        rail = args[5] if len(args) >= 6 else "Cash App"
        print("Added & synced hotel:", json.dumps(add_hotel(args[1], args[2], float(args[3]), pct, rail), indent=2))
    elif args[0] == "ack-hotel" and len(args) >= 2:
        contact = args[2] if len(args) >= 3 else "Property Desk"
        print("Updated & synced hotel acknowledgment:", json.dumps(ack_hotel(args[1], contact), indent=2))
    elif args[0] == "add-flight" and len(args) >= 3:
        tier = args[3] if len(args) >= 4 else "Discount / Compare"
        rail = args[4] if len(args) >= 5 else "Cash App"
        print("Added & synced flight desk:", json.dumps(add_flight(args[1], args[2], tier, rail), indent=2))
    elif args[0] == "add-ride" and len(args) >= 3:
        note = args[3] if len(args) >= 4 else "Point-to-point & airport pickup"
        rail = args[4] if len(args) >= 5 else "Cash App"
        print("Added & synced ride-share desk:", json.dumps(add_rideshare(args[1], args[2], note, rail), indent=2))
    elif args[0] == "sendout":
        recip = args[1] if len(args) >= 2 else "Travel / Hotel Partner"
        chan = args[2] if len(args) >= 3 else "Partner Outreach Packet"
        path = sendout(recip, chan)
        print("Saved travel send-out packet:", path)
        print(path.read_text(encoding="utf-8"))
    else:
        print("Usage:")
        print("  travel_hub.py sync")
        print('  travel_hub.py add-hotel "<Property Name>" "<City>" <PublicRate> [DiscountPct=5.0] [Rail=Cash App]')
        print('  travel_hub.py ack-hotel <hotel_id> "<Contact Name>"')
        print('  travel_hub.py add-flight "<Route / Offer>" "<Partner>" [FareTier] [Rail=Cash App]')
        print('  travel_hub.py add-ride "<Zone>" "<Partner>" [RateNote] [Rail=Cash App]')
        print('  travel_hub.py sendout "<Recipient>" "<Channel>"')


if __name__ == "__main__":
    main()
