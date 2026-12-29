import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path.home() / "coop"
OUT_DIR = BASE_DIR / "out"
HTML_PATH = OUT_DIR / "index.html"
REGISTRY_PATH = OUT_DIR / "partner_games.json"


def load_registry() -> list[dict]:
    if not REGISTRY_PATH.exists():
        return []
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_registry(records: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(records, indent=2), encoding="utf-8")


def repair_known_terms(records: list[dict]) -> list[dict]:
    changed = False
    for row in records:
        if row.get("slot_id") == "slot_002" and row.get("terms_detail") == "50 upfront placement":
            row["terms_detail"] = "$250 upfront placement"
            changed = True
    if changed:
        save_registry(records)
    return records


def add_game_slot(
    game_name: str,
    studio_name: str,
    payout_model: str,
    terms_detail: str,
    payout_rail: str = "Cash App",
    launch_url: str = "",
) -> dict:
    records = repair_known_terms(load_registry())
    entry = {
        "slot_id": f"slot_{len(records) + 1:03d}",
        "game_name": game_name.strip(),
        "studio_name": studio_name.strip() or "Partner Studio",
        "payout_model": payout_model.strip(),
        "terms_detail": terms_detail.strip(),
        "payout_rail": payout_rail.strip(),
        "launch_url": launch_url.strip(),
        "payout_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_note": "",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    records.append(entry)
    save_registry(records)
    return entry


def settle_game_slot(slot_id: str, rail: str | None = None, note: str = "") -> dict | None:
    records = repair_known_terms(load_registry())
    for row in records:
        if row.get("slot_id") == slot_id.strip():
            row["payout_status"] = "verified_settled"
            if rail:
                row["payout_rail"] = rail.strip()
            row["settled_at"] = datetime.now(timezone.utc).isoformat()
            if note:
                row["settlement_note"] = note.strip()
            save_registry(records)
            return row
    return None


def sync_html_slots() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html = HTML_PATH.read_text(encoding="utf-8") if HTML_PATH.exists() else "<html><body></body></html>"
    records = repair_known_terms(load_registry())
    slots_json = json.dumps(records)

    panel = f"""<section id="coop-partner-game-slots" style="max-width:1100px;margin:24px auto;padding:22px;border-radius:16px;background:#090d16;border:1px solid #10b981;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;">
    <div>
      <h2 style="margin:0;font-size:1.3rem;color:#6ee7b7;">Coop App Game Slot Registry (Paid Partner &amp; Cash Games)</h2>
      <p style="margin:4px 0 0;color:#cbd5e1;font-size:0.9rem;">Add partner games paying via Flat Placement Fee, 10% Rev-Share / Royalty, or CPA / Affiliate with Cash App / PayPal / eCheck settlement.</p>
    </div>
    <span style="padding:5px 11px;border-radius:999px;background:#064e3b;color:#6ee7b7;border:1px solid #10b981;font-size:0.8rem;font-weight:700;">VERIFIED PAYOUT TRACKING ONLY</span>
  </div>

  <form onsubmit="addPartnerGameFromUI(event)" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:16px;background:#111827;padding:14px;border-radius:12px;border:1px solid #1f2937;">
    <input id="pg-game-name" type="text" required placeholder="Game Title (e.g. Turbo Drift)" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
    <input id="pg-studio-name" type="text" placeholder="Studio / Partner Name" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
    <select id="pg-payout-model" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
      <option value="10% Rev-Share / Royalty">10% Rev-Share / Royalty</option>
      <option value="Flat Placement Fee">Flat Placement Fee</option>
      <option value="CPA / Affiliate Per-Action">CPA / Affiliate Per-Action</option>
    </select>
    <select id="pg-payout-rail" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
      <option value="Cash App">Cash App</option>
      <option value="PayPal">PayPal</option>
      <option value="eCheck">eCheck</option>
    </select>
    <input id="pg-terms-detail" type="text" required placeholder="Terms (e.g. 10% net rev-share or $250 flat)" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
    <input id="pg-launch-url" type="text" placeholder="Game / Partner Link (optional)" style="padding:10px;border-radius:8px;border:1px solid #374151;background:#030712;color:#f8fafc;">
    <button type="submit" style="grid-column:1 / -1;padding:11px 16px;border-radius:10px;border:none;background:linear-gradient(135deg,#10b981,#f59e0b);color:#030712;font-weight:800;cursor:pointer;">+ Add Paid Game Slot to Coop</button>
  </form>

  <div id="partner-game-slot-list" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;"></div>
</section>
<script>
let _coopGameSlots = {slots_json};
function renderPartnerGameSlots() {{
  const box = document.getElementById("partner-game-slot-list");
  if (!box) return;
  if (!_coopGameSlots.length) {{
    box.innerHTML = '<div style="padding:14px;border-radius:10px;background:#111827;border:1px dashed #475569;color:#94a3b8;font-size:0.88rem;">No partner game slots logged yet. Use the form above or <code>partner_game_slots.py add</code> in Termux to register a paid game deal.</div>';
    return;
  }}
  box.innerHTML = _coopGameSlots.map(s => `
    <div style="padding:14px;border-radius:12px;background:#111827;border:1px solid #38bdf8;">
      <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
        <strong style="color:#fef08a;font-size:1rem;">${{s.game_name}}</strong>
        <span style="padding:2px 8px;border-radius:999px;background:#064e3b;color:#6ee7b7;font-size:0.74rem;font-weight:700;">${{s.payout_model}}</span>
      </div>
      <p style="margin:6px 0 4px;color:#cbd5e1;font-size:0.84rem;">Partner: <strong>${{s.studio_name}}</strong> • Rail: <strong>${{s.payout_rail}}</strong></p>
      <p style="margin:0 0 8px;color:#94a3b8;font-size:0.82rem;">Terms: ${{s.terms_detail}}</p>
      <span style="display:inline-block;padding:3px 8px;border-radius:6px;background:#1e293b;color:#e0f2fe;font-size:0.75rem;">Status: ${{s.payout_status}}</span>
    </div>
  `).join("");
}}
function addPartnerGameFromUI(ev) {{
  ev.preventDefault();
  const game_name = document.getElementById("pg-game-name").value.trim();
  const studio_name = (document.getElementById("pg-studio-name").value.trim() || "Partner Studio");
  const payout_model = document.getElementById("pg-payout-model").value;
  const payout_rail = document.getElementById("pg-payout-rail").value;
  const terms_detail = document.getElementById("pg-terms-detail").value.trim();
  const launch_url = document.getElementById("pg-launch-url").value.trim();
  if (!game_name || !terms_detail) return;
  _coopGameSlots.push({{
    slot_id: "slot_" + String(_coopGameSlots.length + 1).padStart(3, "0"),
    game_name, studio_name, payout_model, payout_rail, terms_detail, launch_url,
    payout_status: "awaiting_verified_settlement"
  }});
  renderPartnerGameSlots();
  ev.target.reset();
  if (typeof openModal === "function") openModal("Game Slot Added: " + game_name, payout_model + " via " + payout_rail + " — " + terms_detail);
  if (typeof roomSpeak === "function") roomSpeak(game_name + " added to paid game slots.");
}}
renderPartnerGameSlots();
</script>"""

    pattern = r'<section id="coop-partner-game-slots".*?</section>\s*<script>.*?renderPartnerGameSlots\(\);.*?</script>'
    if re.search(pattern, html, flags=re.S):
        html = re.sub(pattern, panel, html, flags=re.S)
    elif "</body>" in html:
        html = html.replace("</body>", panel + "\n</body>")
    else:
        html = html + "\n" + panel

    HTML_PATH.write_text(html, encoding="utf-8")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "sync":
        sync_html_slots()
        print(f"Synced {len(load_registry())} partner game slots into {HTML_PATH}")
        return
    if args[0] == "list":
        print(json.dumps(repair_known_terms(load_registry()), indent=2))
        return
    if args[0] == "add" and len(args) >= 5:
        _, game_name, studio_name, payout_model, terms_detail = args[:5]
        payout_rail = args[5] if len(args) > 5 else "Cash App"
        launch_url = args[6] if len(args) > 6 else ""
        item = add_game_slot(game_name, studio_name, payout_model, terms_detail, payout_rail, launch_url)
        sync_html_slots()
        print("Added & synced game slot:", json.dumps(item, indent=2))
        return
    if args[0] == "settle" and len(args) >= 2:
        slot_id = args[1]
        rail = args[2] if len(args) > 2 else None
        note = args[3] if len(args) > 3 else ""
        updated = settle_game_slot(slot_id, rail, note)
        if not updated:
            print(f"Slot not found: {slot_id}")
            sys.exit(1)
        sync_html_slots()
        print("Settled & synced game slot:", json.dumps(updated, indent=2))
        return
    print("Usage: partner_game_slots.py [sync|list|add <game> <studio> <model> <terms> [rail] [url]|settle <slot_id> [rail] [note]]")


if __name__ == "__main__":
    main()
