from pathlib import Path

p = Path("coop_discount_stay_travel.html")
html = p.read_text(encoding="utf-8")

marker = "<!-- COOP_ALL_TRANSPORT_MODES -->"
if marker not in html:
    block = f"""
{marker}
<section id="allModesSection" style="max-width:1200px;margin:28px auto;padding:20px;border:1px solid #334155;border-radius:16px;background:#0b1220;color:#f8fafc;font-family:system-ui,sans-serif;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
    <div>
      <h2 style="margin:0;">Every Mode of Transportation &amp; Discount Desk (12 Lanes)</h2>
      <p style="margin:6px 0 0;color:#94a3b8;">Includes bicycles, e-bikes, scooters, ferries, RVs, rail, air, charters, freight, and stays. Routed via Cash App, PayPal, or eCheck.</p>
    </div>
    <div id="coopModeFilters" style="display:flex;flex-wrap:wrap;gap:8px;"></div>
  </div>
  <div id="coopAllModesGrid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:16px;"></div>
</section>
<script>
(function() {{
  const MODES = [
    ["stays", "Stays, Hotels & RV Parks", "Affiliate / Partner Commission + Concierge", "Partner-confirmed discount target"],
    ["air", "Commercial Airlines", "Affiliate / CPA or Flat Deal-Search Fee", "Multi-leg & fare comparison"],
    ["rideshare", "Rideshare (Uber, Lyft & Regional)", "Partner Referral / Dispatch Setup", "Airport & hotel pickups"],
    ["private_car", "Private Cars, Black Car & Taxis", "Upfront Dispatch Fee or Partner Split", "Sedans, chauffeurs, licensed cabs"],
    ["shuttles", "Shuttles, Vans & Group Coaches", "Upfront Booking / Charter Fee", "Sprinter vans & event coaches"],
    ["rail", "Amtrak, Commuter & High-Speed Rail", "Itinerary Concierge / Partner Link", "Intercity & metro corridors"],
    ["transit_ferry", "Buses, Light Rail, Ferries & Water Taxis", "Route Intake / Partner Guide", "City transit & harbor crossings"],
    ["rentals", "Rental Cars, SUVs & Campervans/RVs", "Affiliate Commission or Deal Search", "One-way & extended rentals"],
    ["micro", "Bicycles, E-Bikes, Scooters & Bikeshare", "Gear/Rental Affiliate + Local Desk", "Commuter bikes, rentals & trails"],
    ["charters", "Helicopters, Jets, Boats & Seaplanes", "Upfront Concierge / Sourcing Fee", "Operator-verified charters"],
    ["freight", "Cargo, Couriers, Tow & Freight", "Dispatch Split / Sourcing Fee", "LTL, hotshot & vehicle transport"],
    ["future", "Autonomous, eVTOL & Drone Logistics", "Partner Waitlist / Desk Intake", "Emerging corridor tracking"]
  ];
  const grid = document.getElementById("coopAllModesGrid");
  const filters = document.getElementById("coopModeFilters");
  if (!grid || !filters) return;
  const render = (cat) => {{
    grid.innerHTML = MODES
      .filter(([k]) => cat === "all" || k === cat)
      .map(([k, title, earn, note]) => `
        <article style="border:1px solid #1e293b;border-radius:12px;padding:14px;background:#0f172a;">
          <div style="font-size:12px;color:#38bdf8;text-transform:uppercase;letter-spacing:.08em;">${{k.replace("_"," ")}}</div>
          <h3 style="margin:6px 0;font-size:16px;">${{title}}</h3>
          <p style="margin:0 0 8px;color:#cbd5e1;font-size:14px;">${{note}}</p>
          <div style="font-size:13px;color:#34d399;"><strong>Earn:</strong> ${{earn}}</div>
          <div style="font-size:12px;color:#94a3b8;margin-top:4px;">Rails: Cash App • PayPal • eCheck</div>
        </article>
      `).join("");
  }};
  [["all", "All (12)"], ...MODES.map(([k, t]) => [k, t.split(" ")[0]])].forEach(([k, label], i) => {{
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.style.cssText = "padding:6px 10px;border-radius:8px;border:1px solid #334155;background:" + (i===0?"#38bdf8":"#1e293b") + ";color:" + (i===0?"#061018":"#f8fafc") + ";cursor:pointer;font-size:12px;";
    b.onclick = () => {{
      [...filters.children].forEach(x => {{ x.style.background="#1e293b"; x.style.color="#f8fafc"; }});
      b.style.background="#38bdf8"; b.style.color="#061018";
      render(k);
    }};
    filters.appendChild(b);
  }});
  render("all");
}})();
</script>
"""
    if "</body>" in html:
        html = html.replace("</body>", block + "\n</body>", 1)
    else:
        html += block
    p.write_text(html, encoding="utf-8")
    print("Added 12-mode transport catalog.")
else:
    print("Already present.")
