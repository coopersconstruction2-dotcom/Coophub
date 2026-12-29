import html
import json
from pathlib import Path

out = Path.home() / "coop/out"
gh = Path.home() / "coop/github_pages_site"
out.mkdir(parents=True, exist_ok=True)

desk_path = out / "travel_desk.json"
desk = json.loads(desk_path.read_text(encoding="utf-8")) if desk_path.exists() else {}
hotels = desk.get("hotels", [])

modes = [
    ("stays_hotels", "stays", "Stays & Discount Hotels", "Partner / Affiliate Commission + Concierge Option", "Hotels, motels, suites & short stays; binding partner rates require property confirmation."),
    ("flights_airlines", "public_and_commercial_air", "Flights (All Airlines)", "Affiliate / CPA or Flat Deal-Search Fee", "Domestic & international airlines, fare comparisons & custom multi-leg flight requests."),
    ("rideshare_apps", "private_and_on_demand", "Rideshare Apps (Uber, Lyft & Regional)", "Partner / Referral & Dispatch Setup", "Airport, hotel & city trips across Uber, Lyft & regional on-demand ride apps."),
    ("private_car_chauffeur", "private_transport", "Private Cars, Black Car, Chauffeur & Taxis", "Upfront Dispatch / Concierge Fee or Partner Split", "Private sedans, executive black cars, chauffeurs & licensed taxi dispatch."),
    ("private_shuttles_coaches", "private_transport", "Private Shuttles, Vans & Group Coaches", "Upfront Booking / Group Charter Fee", "Private airport/hotel vans, Sprinter shuttles & dedicated group or event coaches."),
    ("rail_amtrak", "public_and_intercity_rail", "Rail Systems & Amtrak", "Itinerary Concierge / Partner Link", "Amtrak routes, intercity trains, high-speed rail & regional rail corridors."),
    ("public_transit", "public_transport", "Public Transit (Metro, Bus, Light Rail & Ferries)", "Traveler Guide / Custom Route Intake", "City buses, subways/metros, light rail & public ferries worldwide."),
    ("rental_cars", "private_self_drive", "Rental Cars & Self-Drive Vehicles", "Affiliate / Partner Commission or Deal Search", "Airport & city car rentals, SUVs, economy vehicles & one-way trips."),
    ("private_charters_helicopters_marine", "private_charters", "Helicopters, Private Jets & Boat/Marine Charters", "Upfront Concierge / Charter Sourcing Fee", "Helicopter transfers, private air charters & boat/marine charters with verified operator terms."),
]

data = {
    "app_name": "Coop Discount Stay/Travel",
    "coop_linked": True,
    "scope": "nationwide_and_worldwide",
    "regions": "Global | All Countries",
    "transport_coverage": "all_public_and_private_transportation",
    "payout_rails": ["Cash App", "PayPal", "eCheck"],
    "modes": [
        {
            "mode_id": mid,
            "category": cat,
            "label": lbl,
            "scope": "Global | All Countries",
            "monetization": mono,
            "settlement_rails": ["Cash App", "PayPal", "eCheck"],
            "status": "active_desk",
            "notes": note,
        }
        for mid, cat, lbl, mono, note in modes
    ],
}

(out / "coop_discount_stay_travel.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

cat_buttons = ['<button class="chip active" type="button" data-cat="all">All Modes (9)</button>']
seen = []
for _, cat, _, _, _ in modes:
    if cat not in seen:
        seen.append(cat)
        cat_buttons.append(f'<button class="chip" type="button" data-cat="{html.escape(cat)}">{html.escape(cat.replace("_", " ").title())}</button>')

mode_cards = []
for m in data["modes"]:
    mode_cards.append(
        "<div class='card mode-item' data-cat='" + html.escape(m["category"]) + "'>"
        "<div class='card-top'><h3>" + html.escape(m["label"]) + "</h3>"
        "<span class='badge'>" + html.escape(m["scope"]) + "</span></div>"
        "<p class='meta'>Type: " + html.escape(m["category"]) + " | Status: " + html.escape(m["status"]) + "</p>"
        "<p>" + html.escape(m["notes"]) + "</p>"
        "<p class='pay'><strong>How We Get Paid:</strong> " + html.escape(m["monetization"]) + "</p>"
        "<p class='pay'><strong>Settlement Rails:</strong> Cash App, PayPal, eCheck</p>"
        "</div>"
    )

hotel_cards = []
for h in hotels:
    hotel_cards.append(
        "<div class='card'>"
        "<div class='card-top'><h3>" + html.escape(str(h.get("property_name", ""))) + "</h3>"
        "<span class='badge'>" + html.escape(str(h.get("hotel_ack_status", ""))) + "</span></div>"
        "<p>" + html.escape(str(h.get("city", ""))) + " | Public: $" + f"{float(h.get('public_rate_usd', 0)):.2f}"
        + " -> Coop Target (" + f"{float(h.get('coop_discount_pct', 0)):.1f}" + "%): <strong>$"
        + f"{float(h.get('coop_rate_usd', 0)):.2f}" + "</strong></p>"
        "<p class='meta'>Rail: " + html.escape(str(h.get("payout_rail", "Cash App")))
        + " | Payout Status: " + html.escape(str(h.get("payout_status", ""))) + "</p>"
        "</div>"
    )

mode_select_opts = "\n".join(
    "<option value='" + html.escape(m["label"]) + "'>" + html.escape(m["label"]) + "</option>"
    for m in data["modes"]
)

post_text = (
    "Coop Discount Stay/Travel (Global | All Countries): Stays & hotels, flights across airlines, "
    "Uber & Lyft, private cars/chauffeurs/shuttles, Amtrak & rail systems, public transit, "
    "car rentals, and helicopters/charters. Settled via Cash App, PayPal, or eCheck with logged references."
)

page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Coop Discount Stay/Travel</title>
<style>
  body { font-family: Arial, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 20px; line-height: 1.5; }
  .wrap { max-width: 1160px; margin: 0 auto; }
  .topbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; background: #111827; border: 1px solid #38bdf8; border-radius: 14px; padding: 16px 20px; margin-bottom: 18px; }
  h1 { margin: 0; color: #7dd3fc; font-size: 1.55rem; }
  h2 { margin: 24px 0 12px; color: #67e8f9; font-size: 1.2rem; }
  .sub { margin: 4px 0 0; color: #cbd5e1; font-size: 0.92rem; }
  .nav { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
  .nav a, .btn { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 9px; padding: 8px 13px; text-decoration: none; font-size: 0.88rem; cursor: pointer; display: inline-block; }
  .btn-primary { background: #0284c7; border-color: #38bdf8; color: #ffffff; font-weight: bold; }
  .btn-success { background: #059669; border-color: #34d399; color: #ffffff; font-weight: bold; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
  .chip { background: #111827; color: #cbd5e1; border: 1px solid #334155; border-radius: 999px; padding: 6px 12px; font-size: 0.82rem; cursor: pointer; }
  .chip.active { background: #083344; color: #67e8f9; border-color: #38bdf8; font-weight: bold; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }
  .card { background: #111827; border: 1px solid #1e293b; border-radius: 12px; padding: 16px; }
  .card-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .card h3 { margin: 0; color: #fef08a; font-size: 1rem; }
  .badge { background: #083344; color: #67e8f9; border: 1px solid #06b6d4; border-radius: 999px; padding: 2px 9px; font-size: 0.74rem; white-space: nowrap; }
  .meta { font-family: monospace; font-size: 0.78rem; color: #94a3b8; margin: 6px 0; }
  .pay { font-size: 0.88rem; color: #e2e8f0; margin: 4px 0; }
  .panel { background: #111827; border: 1px solid #334155; border-radius: 14px; padding: 18px; margin-top: 20px; }
  .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-bottom: 12px; }
  input, select, textarea { width: 100%; box-sizing: border-box; background: #090d16; color: #f8fafc; border: 1px solid #334155; border-radius: 9px; padding: 9px; font-family: inherit; }
  textarea { min-height: 82px; }
  .modal-backdrop { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.82); display: none; align-items: center; justify-content: center; padding: 16px; z-index: 50; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: #111827; border: 1px solid #38bdf8; border-radius: 14px; max-width: 440px; width: 100%; padding: 20px; }
  .status-line { font-size: 0.86rem; color: #6ee7b7; margin-top: 8px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <h1>Coop Discount Stay/Travel</h1>
      <p class="sub">Global | All Countries - Stays, All Airlines, Uber &amp; Lyft, Private Cars/Shuttles, Amtrak &amp; Rail, Public Transit, Car Rentals &amp; Helicopters/Charters</p>
    </div>
    <div>
      <span id="sessionBadge" class="badge" style="margin-right:8px;">Guest Mode</span>
      <button class="btn btn-primary" type="button" id="openSignInBtn">Sign In / Access</button>
    </div>
  </div>

  <div class="nav">
    <a href="#modesSection">All Travel Modes</a>
    <a href="#requestSection">Build Trip / Stay Request</a>
    <a href="#payoutSection">How We Get Paid</a>
    <a href="#staysSection">Tracked Stays</a>
    <a href="#shareSection">Post / Share</a>
  </div>

  <div id="modesSection">
    <h2>All Stays, Public Transit &amp; Private Transportation Modes (9)</h2>
    <div class="chips" id="catChips">""" + "".join(cat_buttons) + """</div>
    <div class="grid" id="modeCards">""" + "".join(mode_cards) + """</div>
  </div>

  <div class="panel" id="requestSection">
    <h2>Where Are You Going &amp; What Do You Need? (Step-by-Step Request Builder)</h2>
    <p class="sub">Pick your origin, destination, travel mode, dates/notes, and settlement rail so nothing is missed.</p>
    <div class="form-grid">
      <input id="fromPlace" placeholder="Starting From (City, Airport, Station or Address)">
      <input id="toPlace" placeholder="Going To (City, Country, Hotel or Hub)">
      <select id="modeChoice">""" + mode_select_opts + """</select>
      <select id="railChoice">
        <option value="Cash App">Pay / Settle via Cash App</option>
        <option value="PayPal">Pay / Settle via PayPal</option>
        <option value="eCheck">Pay / Settle via eCheck</option>
      </select>
    </div>
    <div class="form-grid">
      <input id="travelDates" placeholder="Dates / Timing (e.g., Dec 20 - Dec 23 or Today)">
      <input id="travelNotes" placeholder="Passengers, Bags, Budget or Special Notes">
    </div>
    <button class="btn btn-success" type="button" id="makeBriefBtn">Create Request Summary</button>
    <button class="btn" type="button" id="copyBriefBtn">Copy Summary</button>
    <p class="sub" style="margin-top:10px;">Request Summary (Ready to send, paste, or log):</p>
    <textarea id="briefBox" readonly placeholder="Fill in your trip/stay details and click Create Request Summary."></textarea>
    <div class="status-line" id="briefStatus"></div>
  </div>

  <div class="panel" id="payoutSection">
    <h2>How We Get Paid &amp; Settlement Rules</h2>
    <p class="sub"><strong>Accepted Rails:</strong> Cash App, PayPal, and eCheck.</p>
    <p class="sub"><strong>Upfront Setup / Concierge Fees:</strong> Collected upfront via Cash App, PayPal, or eCheck before custom sourcing or dispatch work starts.</p>
    <p class="sub"><strong>Partner / Referral &amp; Property Shares:</strong> Tracked clearly; binding hotel/partner rate shares require explicit confirmation, and settled payouts are recorded with exact date, amount, method, and transaction reference ID.</p>
  </div>

  <div id="staysSection">
    <h2>Tracked Property Rates &amp; Acknowledgment Status</h2>
    <div class="grid">""" + ("".join(hotel_cards) if hotel_cards else "<div class='card'>No hotel entries in travel_desk.json yet.</div>") + """</div>
  </div>

  <div class="panel" id="shareSection">
    <h2>Post Across Platforms &amp; Timelines</h2>
    <p class="sub">Use this clean caption with your live hosted URL across social feeds and timelines (keep all rate/availability details accurate and verified):</p>
    <textarea readonly>""" + html.escape(post_text) + """</textarea>
  </div>
</div>

<div class="modal-backdrop" id="signInModal" role="dialog" aria-modal="true" aria-labelledby="signInTitle">
  <div class="modal-box">
    <h3 id="signInTitle" style="margin:0 0 8px;color:#7dd3fc;">Sign In / Coop Access</h3>
    <p class="sub" style="margin-bottom:12px;">Enter your name/handle and role for this browser session (local session label only; no external password authentication).</p>
    <div style="margin-bottom:10px;">
      <input id="userNameInput" placeholder="Your Name or Handle (e.g., Steven Cooper)">
    </div>
    <div style="margin-bottom:14px;">
      <select id="userRoleInput">
        <option value="Traveler / Client">Traveler / Client</option>
        <option value="Travel / Transport Partner">Travel / Transport Partner</option>
        <option value="Coop Desk Operator">Coop Desk Operator</option>
      </select>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;">
      <button class="btn" type="button" id="closeSignInBtn">Cancel</button>
      <button class="btn btn-primary" type="button" id="saveSignInBtn">Save Session</button>
    </div>
  </div>
</div>

<script>
  const modal = document.getElementById('signInModal');
  const badge = document.getElementById('sessionBadge');
  const nameInp = document.getElementById('userNameInput');
  const roleInp = document.getElementById('userRoleInput');

  function refreshBadge() {
    const savedName = sessionStorage.getItem('coop_travel_user') || '';
    const savedRole = sessionStorage.getItem('coop_travel_role') || '';
    badge.textContent = savedName ? (savedName + ' (' + (savedRole || 'Member') + ')') : 'Guest Mode';
  }
  refreshBadge();

  document.getElementById('openSignInBtn').addEventListener('click', () => {
    nameInp.value = sessionStorage.getItem('coop_travel_user') || '';
    roleInp.value = sessionStorage.getItem('coop_travel_role') || 'Traveler / Client';
    modal.classList.add('open');
  });
  document.getElementById('closeSignInBtn').addEventListener('click', () => modal.classList.remove('open'));
  document.getElementById('saveSignInBtn').addEventListener('click', () => {
    const n = nameInp.value.trim();
    const r = roleInp.value;
    if (n) { sessionStorage.setItem('coop_travel_user', n); } else { sessionStorage.removeItem('coop_travel_user'); }
    sessionStorage.setItem('coop_travel_role', r);
    refreshBadge();
    modal.classList.remove('open');
  });

  const chips = document.querySelectorAll('#catChips .chip');
  const modeItems = document.querySelectorAll('#modeCards .mode-item');
  chips.forEach(ch => {
    ch.addEventListener('click', () => {
      chips.forEach(x => x.classList.remove('active'));
      ch.classList.add('active');
      const cat = ch.dataset.cat;
      modeItems.forEach(item => {
        item.style.display = (cat === 'all' || item.dataset.cat === cat) ? '' : 'none';
      });
    });
  });

  document.getElementById('makeBriefBtn').addEventListener('click', () => {
    const fromP = document.getElementById('fromPlace').value.trim() || 'Any Origin';
    const toP = document.getElementById('toPlace').value.trim() || 'Global | All Countries';
    const modeV = document.getElementById('modeChoice').value;
    const railV = document.getElementById('railChoice').value;
    const datesV = document.getElementById('travelDates').value.trim() || 'Flexible';
    const notesV = document.getElementById('travelNotes').value.trim() || 'None';
    const who = sessionStorage.getItem('coop_travel_user') || 'Guest';
    document.getElementById('briefBox').value =
      'Coop Discount Stay/Travel Request | From: ' + who + ' | Mode: ' + modeV +
      ' | Route: ' + fromP + ' -> ' + toP + ' | Dates: ' + datesV +
      ' | Settlement Rail: ' + railV + ' | Notes: ' + notesV +
      ' | Verified availability & terms required before booking.';
    document.getElementById('briefStatus').textContent = 'Request summary ready.';
  });

  document.getElementById('copyBriefBtn').addEventListener('click', async () => {
    const txt = document.getElementById('briefBox').value;
    if (!txt) return;
    try {
      await navigator.clipboard.writeText(txt);
      document.getElementById('briefStatus').textContent = 'Copied request summary to clipboard.';
    } catch (e) {
      document.getElementById('briefStatus').textContent = 'Select and copy the text box above.';
    }
  });
</script>
</body>
</html>
"""

html_out = out / "coop_discount_stay_travel.html"
html_out.write_text(page, encoding="utf-8")

if gh.exists():
    (gh / "coop_discount_stay_travel.json").write_text(
        (out / "coop_discount_stay_travel.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (gh / "coop_discount_stay_travel.html").write_text(page, encoding="utf-8")

print("Updated Coop Discount Stay/Travel page with Sign In, buttons, request builder & payout rules.")
