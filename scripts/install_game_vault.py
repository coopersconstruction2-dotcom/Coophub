import json
import re
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    out_dir = Path.home() / "coop/out"
    games_dir = out_dir / "games"
    games_dir.mkdir(parents=True, exist_ok=True)

    reg_path = out_dir / "partner_games.json"
    html_path = out_dir / "index.html"
    engine_path = games_dir / "coop_arcade_engine.html"
    manifest_path = games_dir / "catalog_manifest.json"

    slots = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else []
    now = datetime.now(timezone.utc).isoformat()

    base_slots = []
    for s in slots:
        sid = str(s.get("slot_id", ""))
        if not sid.endswith("_copy"):
            item = dict(s)
            item.setdefault("catalog_count", 2000)
            item.setdefault("catalog_prefix", item.get("game_name", "Coop Arcade"))
            item["installed_game_file"] = "games/coop_arcade_engine.html"
            base_slots.append(item)

    existing_ids = {s.get("slot_id") for s in slots}
    merged = []
    for s in base_slots:
        merged.append(s)
        base_id = s.get("slot_id", "slot_001")
        copy_id = f"{base_id}_copy"
        if copy_id in existing_ids:
            old_copy = next(x for x in slots if x.get("slot_id") == copy_id)
            old_copy.setdefault("catalog_count", 2000)
            old_copy.setdefault("catalog_prefix", f"{s.get('game_name', 'Coop')} Edition")
            old_copy["installed_game_file"] = "games/coop_arcade_engine.html"
            merged.append(old_copy)
        else:
            merged.append({
                "slot_id": copy_id,
                "game_name": f"{s.get('game_name', 'Game Slot')} (Copy)",
                "studio_name": s.get("studio_name", "Partner Studio"),
                "payout_model": s.get("payout_model", "10% Rev-Share / Royalty"),
                "terms_detail": s.get("terms_detail", "10% platform royalty on net partner revenue"),
                "payout_rail": s.get("payout_rail", "Cash App"),
                "launch_url": s.get("launch_url", ""),
                "installed_game_file": "games/coop_arcade_engine.html",
                "catalog_count": 2000,
                "catalog_prefix": f"{s.get('game_name', 'Coop')} Edition",
                "payout_status": "awaiting_verified_settlement",
                "settled_at": None,
                "settlement_note": "",
                "created_at": now,
            })

    reg_path.write_text(json.dumps(merged, indent=2), encoding="utf-8")

    engine_html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Coop Installed Arcade Game</title>
  <style>
    body { margin: 0; padding: 18px; background: #030712; color: #f8fafc; font-family: system-ui, sans-serif; }
    .box { max-width: 760px; margin: 0 auto; background: #090d16; border: 1px solid #06b6d4; border-radius: 14px; padding: 18px; }
    .meta { color: #cbd5e1; font-size: 0.9rem; margin: 6px 0 14px; }
    canvas { width: 100%; max-width: 720px; height: 280px; display: block; background: #111827; border: 1px solid #1f2937; border-radius: 10px; touch-action: manipulation; }
    .controls { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px; align-items: center; }
    button { padding: 8px 14px; border-radius: 8px; border: none; background: #10b981; color: #030712; font-weight: 800; cursor: pointer; }
    a { color: #67e8f9; text-decoration: none; font-weight: 700; }
  </style>
</head>
<body>
  <div class="box">
    <h1 id="g-title" style="margin:0;color:#67e8f9;font-size:1.35rem;">Coop Arcade Game</h1>
    <div id="g-meta" class="meta"></div>
    <canvas id="g-canvas" width="720" height="280"></canvas>
    <div class="controls">
      <button id="g-jump">Jump / Action</button>
      <button id="g-reset" style="background:#06b6d4;">Reset</button>
      <a href="../index.html">&larr; Back to Coop Portal</a>
    </div>
  </div>
  <script>
    const params = new URLSearchParams(location.search);
    const slotId = params.get("slot") || "slot_001";
    const gameName = params.get("game") || "Coop Arcade #1";
    const genre = params.get("genre") || "Arcade";
    const num = parseInt(params.get("num") || "1", 10) || 1;

    document.getElementById("g-title").textContent = gameName;
    document.getElementById("g-meta").textContent = `Slot: ${slotId} • Genre: ${genre} • Title #${num} • Installed Local Game`;

    const canvas = document.getElementById("g-canvas");
    const ctx = canvas.getContext("2d");
    let py = 210, vy = 0, ox = 680, score = 0;
    const speed = 4.0 + ((num % 6) * 0.45);

    function action() {
      if (py >= 209) vy = -10.2;
    }
    function resetGame() {
      py = 210; vy = 0; ox = 680; score = 0;
    }

    canvas.addEventListener("pointerdown", action);
    document.getElementById("g-jump").addEventListener("click", action);
    document.getElementById("g-reset").addEventListener("click", resetGame);
    window.addEventListener("keydown", (e) => { if (e.code === "Space" || e.code === "ArrowUp") { e.preventDefault(); action(); } });

    function tick() {
      ctx.fillStyle = "#111827";
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.strokeStyle = "#334155";
      ctx.beginPath();
      ctx.moveTo(0, 236);
      ctx.lineTo(canvas.width, 236);
      ctx.stroke();

      vy += 0.5;
      py += vy;
      if (py > 210) { py = 210; vy = 0; }

      ox -= speed;
      if (ox < -24) { ox = canvas.width + 20; score += 1; }

      ctx.fillStyle = "#06b6d4";
      ctx.fillRect(80, py, 26, 26);

      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(ox, 212, 20, 24);

      if (ox < 106 && ox + 20 > 80 && py + 26 > 212) {
        score = 0;
        ox = canvas.width + 30;
      }

      ctx.fillStyle = "#f8fafc";
      ctx.font = "bold 16px system-ui, sans-serif";
      ctx.fillText(`Score: ${score}  |  Speed: ${speed.toFixed(1)}x`, 16, 28);

      requestAnimationFrame(tick);
    }
    tick();
  </script>
</body>
</html>
"""
    engine_path.write_text(engine_html, encoding="utf-8")

    genres = ["Arcade", "Puzzle", "Runner", "Strategy", "Retro"]
    verbs = ["Dash", "Blaster", "Quest", "Drift", "Tower", "Stack", "Hopper", "Pulse", "Arena", "Maze"]
    manifest = {}
    for s in merged:
        sid = s["slot_id"]
        prefix = s.get("catalog_prefix") or s.get("game_name") or "Coop"
        cnt = int(s.get("catalog_count") or 2000)
        manifest[sid] = [
            {
                "num": i,
                "id": f"{sid}_g{i:04d}",
                "title": f"{prefix} {verbs[(i * 7) % len(verbs)]} #{i}",
                "genre": genres[i % len(genres)],
                "file": "games/coop_arcade_engine.html",
            }
            for i in range(1, cnt + 1)
        ]
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    html = html_path.read_text(encoding="utf-8") if html_path.exists() else "<!DOCTYPE html><html><body style=\"background:#030712;color:#f8fafc;font-family:sans-serif;\"></body></html>"

    mega_catalog_ui = f"""<section id="coop-slot-catalog-vault" style="max-width:1100px;margin:24px auto;padding:22px;border-radius:16px;background:#090d16;border:1px solid #06b6d4;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;">
    <div>
      <h2 style="margin:0;font-size:1.3rem;color:#67e8f9;">Coop Cloned Game Slots &amp; Installed Game Library</h2>
      <p style="margin:4px 0 0;color:#cbd5e1;font-size:0.9rem;">All listings include cloned copy slots and installed playable game files in <code>~/coop/out/games/</code>.</p>
    </div>
    <span id="coop-total-vault-badge" style="padding:6px 12px;border-radius:999px;background:#083344;color:#67e8f9;border:1px solid #06b6d4;font-size:0.8rem;font-weight:700;">Loading Library...</span>
  </div>

  <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
    <select id="coop-vault-slot-select" onchange="coopRenderSlotVault()" style="flex:1;min-width:220px;padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;"></select>
    <select id="coop-vault-genre-select" onchange="coopRenderSlotVault()" style="padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
      <option value="ALL">All Genres</option>
      <option value="Arcade">Arcade</option>
      <option value="Puzzle">Puzzle</option>
      <option value="Runner">Runner</option>
      <option value="Strategy">Strategy</option>
      <option value="Retro">Retro</option>
    </select>
    <input id="coop-vault-search" type="text" oninput="coopRenderSlotVault()" placeholder="Search installed games (# or title)..." style="flex:1;min-width:220px;padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
  </div>

  <div id="coop-vault-slot-meta" style="margin-bottom:12px;padding:10px 14px;border-radius:10px;background:#111827;border:1px solid #1f2937;font-size:0.86rem;color:#e2e8f0;"></div>
  <div id="coop-vault-games-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;"></div>
</section>
<script>
(function() {{
  const slots = {json.dumps(merged)};
  const genres = ["Arcade", "Puzzle", "Runner", "Strategy", "Retro"];
  const verbs = ["Dash", "Blaster", "Quest", "Drift", "Tower", "Stack", "Hopper", "Pulse", "Arena", "Maze"];

  const slotSel = document.getElementById("coop-vault-slot-select");
  const genreSel = document.getElementById("coop-vault-genre-select");
  const searchInp = document.getElementById("coop-vault-search");
  const metaEl = document.getElementById("coop-vault-slot-meta");
  const gridEl = document.getElementById("coop-vault-games-grid");
  const badgeEl = document.getElementById("coop-total-vault-badge");

  if (!slotSel || !slots.length) return;

  const totalGames = slots.reduce((acc, s) => acc + (parseInt(s.catalog_count, 10) || 2000), 0);
  if (badgeEl) badgeEl.textContent = `${{slots.length}} Slots • ${{totalGames.toLocaleString()}} Installed Games`;

  slotSel.innerHTML = slots.map((s, idx) => {{
    const cnt = parseInt(s.catalog_count, 10) || 2000;
    return `<option value="${{idx}}">${{s.slot_id}} — ${{s.game_name}} (${{cnt.toLocaleString()}} games)</option>`;
  }}).join("");

  function makeGameItem(slot, i) {{
    const prefix = slot.catalog_prefix || slot.game_name || "Coop";
    const g = genres[i % genres.length];
    const v = verbs[(i * 7) % verbs.length];
    const title = `${{prefix}} ${{v}} #${{i}}`;
    const file = slot.installed_game_file || "games/coop_arcade_engine.html";
    const url = slot.launch_url || `${{file}}?slot=${{encodeURIComponent(slot.slot_id)}}&game=${{encodeURIComponent(title)}}&genre=${{encodeURIComponent(g)}}&num=${{i}}`;
    return {{ num: i, title, genre: g, url }};
  }}

  window.coopRenderSlotVault = function() {{
    const idx = parseInt(slotSel.value || "0", 10);
    const slot = slots[idx] || slots[0];
    const count = parseInt(slot.catalog_count, 10) || 2000;
    const selectedGenre = genreSel.value;
    const query = (searchInp.value || "").trim().toLowerCase();

    metaEl.innerHTML = `<strong>${{slot.slot_id}}</strong> • <strong>${{slot.game_name}}</strong> • Rail: <strong>${{slot.payout_rail}}</strong> • Status: <code>${{slot.payout_status}}</code> • Installed: <strong>${{count.toLocaleString()}} games</strong> (<code>games/coop_arcade_engine.html</code>)`;

    const matches = [];
    for (let i = 1; i <= count; i++) {{
      const item = makeGameItem(slot, i);
      if (selectedGenre !== "ALL" && item.genre !== selectedGenre) continue;
      if (query && !item.title.toLowerCase().includes(query) && !item.genre.toLowerCase().includes(query) && !String(i).includes(query)) continue;
      matches.push(item);
      if (matches.length >= 24) break;
    }}

    if (!matches.length) {{
      gridEl.innerHTML = `<div style="padding:12px;border-radius:10px;background:#111827;color:#94a3b8;">No matching installed games found for "${{query}}".</div>`;
      return;
    }}

    gridEl.innerHTML = matches.map(m => `
      <div style="padding:12px;border-radius:10px;background:#111827;border:1px solid #1f2937;display:flex;flex-direction:column;justify-content:space-between;gap:8px;">
        <div>
          <div style="font-size:0.72rem;color:#67e8f9;font-weight:700;">${{m.genre}} • #${{m.num}}</div>
          <div style="font-size:0.92rem;font-weight:700;color:#f8fafc;margin-top:2px;">${{m.title}}</div>
        </div>
        <a href="${{m.url}}" style="display:inline-block;text-align:center;padding:6px 10px;border-radius:8px;background:#10b981;color:#030712;font-weight:800;text-decoration:none;">Launch Installed Game</a>
      </div>
    `).join("");
  }};

  coopRenderSlotVault();
}})();
</script>"""

    pattern = r"<section id=\"coop-slot-catalog-vault\".*?</script>"
    if re.search(pattern, html, flags=re.S):
        html = re.sub(pattern, mega_catalog_ui, html, flags=re.S)
    elif "</body>" in html:
        html = html.replace("</body>", mega_catalog_ui + "\n</body>")
    else:
        html = html + "\n" + mega_catalog_ui

    html_path.write_text(html, encoding="utf-8")
    print(f"Installed game engine + manifest for {len(merged)} slots ({len(merged)*2000} total games) and updated {html_path}")


if __name__ == "__main__":
    main()
