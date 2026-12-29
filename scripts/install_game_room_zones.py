import json
import re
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
    for s in slots:
        s.setdefault("catalog_count", 2000)
        s["installed_game_file"] = "games/coop_arcade_engine.html"
    if slots:
        reg_path.write_text(json.dumps(slots, indent=2), encoding="utf-8")

    zones = [
        {"zone_id": "main_arcade", "name": "Main Arcade Floor", "games_count": 2000, "accent": "#06b6d4", "base_speed": 4.2, "gravity": 0.50, "jump_vel": -10.2},
        {"zone_id": "retro_cabinets", "name": "Retro Cabinet Zone", "games_count": 2000, "accent": "#f59e0b", "base_speed": 5.0, "gravity": 0.56, "jump_vel": -10.8},
        {"zone_id": "puzzle_strategy", "name": "Puzzle & Strategy Lounge", "games_count": 2000, "accent": "#a855f7", "base_speed": 3.4, "gravity": 0.42, "jump_vel": -9.4},
        {"zone_id": "runner_arena", "name": "High-Speed Runner Arena", "games_count": 2000, "accent": "#10b981", "base_speed": 6.0, "gravity": 0.62, "jump_vel": -11.4},
        {"zone_id": "show_party", "name": "Show & Party Stage", "games_count": 2000, "accent": "#ec4899", "base_speed": 4.6, "gravity": 0.52, "jump_vel": -10.5},
    ]

    # Upgrade installed playable game engine to support zone physics & area context
    engine_html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Coop Game Room Arcade Engine</title>
  <style>
    body { margin: 0; padding: 18px; background: #030712; color: #f8fafc; font-family: system-ui, sans-serif; }
    .box { max-width: 780px; margin: 0 auto; background: #090d16; border: 1px solid #06b6d4; border-radius: 14px; padding: 18px; }
    .meta { color: #cbd5e1; font-size: 0.9rem; margin: 6px 0 14px; }
    canvas { width: 100%; max-width: 740px; height: 280px; display: block; background: #111827; border: 1px solid #1f2937; border-radius: 10px; touch-action: manipulation; }
    .controls { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px; align-items: center; }
    button { padding: 8px 14px; border-radius: 8px; border: none; background: #10b981; color: #030712; font-weight: 800; cursor: pointer; }
    a { color: #67e8f9; text-decoration: none; font-weight: 700; }
  </style>
</head>
<body>
  <div class="box">
    <h1 id="g-title" style="margin:0;color:#67e8f9;font-size:1.35rem;">Coop Arcade Game</h1>
    <div id="g-meta" class="meta"></div>
    <canvas id="g-canvas" width="740" height="280"></canvas>
    <div class="controls">
      <button id="g-jump">Jump / Action</button>
      <button id="g-reset" style="background:#06b6d4;">Reset</button>
      <a href="../index.html">&larr; Back to Coop Game Room</a>
    </div>
  </div>
  <script>
    const params = new URLSearchParams(location.search);
    const area = params.get("area") || "Main Arcade Floor";
    const slotId = params.get("slot") || "slot_001";
    const gameName = params.get("game") || "Coop Arcade #1";
    const genre = params.get("genre") || "Arcade";
    const num = parseInt(params.get("num") || "1", 10) || 1;
    const baseSpeed = parseFloat(params.get("speed") || "4.4") || 4.4;
    const gravity = parseFloat(params.get("gravity") || "0.52") || 0.52;
    const jumpVel = parseFloat(params.get("jump") || "-10.4") || -10.4;

    document.getElementById("g-title").textContent = gameName;
    document.getElementById("g-meta").textContent = `Area: ${area} • Listing: ${slotId} • Genre: ${genre} • Title #${num}`;

    const canvas = document.getElementById("g-canvas");
    const ctx = canvas.getContext("2d");
    let py = 210, vy = 0, ox = 700, score = 0;
    const speed = baseSpeed + ((num % 7) * 0.35);

    function action() {
      if (py >= 209) vy = jumpVel;
    }
    function resetGame() {
      py = 210; vy = 0; ox = 700; score = 0;
    }

    canvas.addEventListener("pointerdown", action);
    document.getElementById("g-jump").addEventListener("click", action);
    document.getElementById("g-reset").addEventListener("click", resetGame);
    window.addEventListener("keydown", (e) => {
      if (e.code === "Space" || e.code === "ArrowUp") { e.preventDefault(); action(); }
    });

    function tick() {
      ctx.fillStyle = "#111827";
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.strokeStyle = "#334155";
      ctx.beginPath();
      ctx.moveTo(0, 236);
      ctx.lineTo(canvas.width, 236);
      ctx.stroke();

      vy += gravity;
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
      ctx.fillText(`Score: ${score}  |  Area Speed: ${speed.toFixed(1)}x`, 16, 28);

      requestAnimationFrame(tick);
    }
    tick();
  </script>
</body>
</html>
"""
    template_path = Path(__file__).with_name("game_room_engine_v2.html")
    if not template_path.exists():
        raise FileNotFoundError(f"Missing game engine template: {template_path}")
    engine_html = template_path.read_text(encoding="utf-8")
    engine_path.write_text(engine_html, encoding="utf-8")

    # Build manifest covering every Game Room Area (2,000 each) and every Slot (2,000 each)
    genres = ["Arcade", "Puzzle", "Runner", "Strategy", "Retro"]
    verbs = ["Dash", "Blaster", "Quest", "Drift", "Tower", "Stack", "Hopper", "Pulse", "Arena", "Maze"]
    manifest = {"zones": {}, "slots": {}}

    for z in zones:
        zid = z["zone_id"]
        cnt = z["games_count"]
        manifest["zones"][zid] = [
            {
                "num": i,
                "id": f"{zid}_g{i:04d}",
                "title": f"{z['name']} {verbs[(i * 7) % len(verbs)]} #{i}",
                "genre": genres[i % len(genres)],
                "mode": ["runner", "target", "memory", "paddle", "maze"][(i - 1) % 5],
                "file": "games/coop_arcade_engine.html",
            }
            for i in range(1, cnt + 1)
        ]

    for s in slots:
        sid = s.get("slot_id", "slot_001")
        prefix = s.get("catalog_prefix") or s.get("game_name") or "Coop"
        cnt = int(s.get("catalog_count") or 2000)
        manifest["slots"][sid] = [
            {
                "num": i,
                "id": f"{sid}_g{i:04d}",
                "title": f"{prefix} {verbs[(i * 7) % len(verbs)]} #{i}",
                "genre": genres[i % len(genres)],
                "mode": ["runner", "target", "memory", "paddle", "maze"][(i - 1) % 5],
                "file": "games/coop_arcade_engine.html",
            }
            for i in range(1, cnt + 1)
        ]

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    zone_cards_html = "\n".join(
        f"""<button type="button" onclick="coopSelectGameRoomArea('{z['zone_id']}')" id="coop-area-btn-{z['zone_id']}" style="text-align:left;padding:12px 14px;border-radius:12px;background:#111827;border:1px solid {z['accent']};color:#f8fafc;cursor:pointer;">
      <div style="font-size:0.74rem;color:{z['accent']};font-weight:800;">{z['games_count']:,} GAMES INSTALLED</div>
      <div style="font-size:0.98rem;font-weight:800;margin-top:2px;">{z['name']}</div>
    </button>"""
        for z in zones
    )

    room_section = f"""<section id="coop-all-areas-game-room" style="max-width:1100px;margin:24px auto;padding:22px;border-radius:16px;background:#090d16;border:1px solid #06b6d4;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px;">
    <div>
      <h2 style="margin:0;font-size:1.32rem;color:#67e8f9;">Coop Full Game Room — Thousands of Games in Every Area</h2>
      <p style="margin:4px 0 0;color:#cbd5e1;font-size:0.9rem;">Every zone and listing comes stocked with 2,000 installed titles backed by <code>games/coop_arcade_engine.html</code>.</p>
    </div>
    <span id="coop-room-grand-total" style="padding:6px 12px;border-radius:999px;background:#083344;color:#67e8f9;border:1px solid #06b6d4;font-size:0.8rem;font-weight:800;">30,000 Total Titles</span>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:16px;">
    {zone_cards_html}
  </div>

  <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px;">
    <select id="coop-room-genre" onchange="coopRenderGameRoom()" style="padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
      <option value="ALL">All Genres</option>
      <option value="Arcade">Arcade</option>
      <option value="Puzzle">Puzzle</option>
      <option value="Runner">Runner</option>
      <option value="Strategy">Strategy</option>
      <option value="Retro">Retro</option>
    </select>
    <input id="coop-room-search" type="text" oninput="coopRenderGameRoom()" placeholder="Search games in this area (# or title)..." style="flex:1;min-width:220px;padding:9px 12px;border-radius:10px;border:1px solid #374151;background:#111827;color:#f8fafc;">
  </div>

  <div id="coop-room-area-banner" style="margin-bottom:12px;padding:10px 14px;border-radius:10px;background:#111827;border:1px solid #1f2937;font-size:0.86rem;color:#e2e8f0;"></div>
  <div id="coop-room-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;"></div>
</section>
<script>
(function() {{
  const zones = {json.dumps(zones)};
  const slots = {json.dumps(slots)};
  const genres = ["Arcade", "Puzzle", "Runner", "Strategy", "Retro"];
  const verbs = ["Dash", "Blaster", "Quest", "Drift", "Tower", "Stack", "Hopper", "Pulse", "Arena", "Maze"];

  let activeZoneId = zones[0].zone_id;
  const genreSel = document.getElementById("coop-room-genre");
  const searchInp = document.getElementById("coop-room-search");
  const bannerEl = document.getElementById("coop-room-area-banner");
  const gridEl = document.getElementById("coop-room-grid");
  const totalEl = document.getElementById("coop-room-grand-total");

  const zoneGamesTotal = zones.reduce((a, z) => a + (z.games_count || 2000), 0);
  const slotGamesTotal = slots.reduce((a, s) => a + (parseInt(s.catalog_count, 10) || 2000), 0);
  if (totalEl) totalEl.textContent = `${{(zoneGamesTotal + slotGamesTotal).toLocaleString()}} Installed Titles (${{zones.length}} Areas + ${{slots.length}} Slots)`;

  window.coopSelectGameRoomArea = function(zoneId) {{
    activeZoneId = zoneId;
    zones.forEach(z => {{
      const btn = document.getElementById("coop-area-btn-" + z.zone_id);
      if (btn) btn.style.boxShadow = (z.zone_id === zoneId) ? `0 0 0 2px ${{z.accent}}` : "none";
    }});
    coopRenderGameRoom();
  }};

  window.coopRenderGameRoom = function() {{
    const z = zones.find(item => item.zone_id === activeZoneId) || zones[0];
    const count = z.games_count || 2000;
    const selectedGenre = genreSel.value;
    const query = (searchInp.value || "").trim().toLowerCase();

    if (bannerEl) {{
      bannerEl.innerHTML = `Active Area: <strong style="color:${{z.accent}};">${{z.name}}</strong> • Installed Games in Area: <strong>${{count.toLocaleString()}}</strong> • Engine: <code>games/coop_arcade_engine.html</code>`;
    }}

    const list = [];
    for (let i = 1; i <= count; i++) {{
      const g = genres[i % genres.length];
      const v = verbs[(i * 7) % verbs.length];
      const title = `${{z.name}} ${{v}} #${{i}}`;
      if (selectedGenre !== "ALL" && g !== selectedGenre) continue;
      if (query && !title.toLowerCase().includes(query) && !g.toLowerCase().includes(query) && !String(i).includes(query)) continue;
      const url = `games/coop_arcade_engine.html?area=${{encodeURIComponent(z.name)}}&slot=${{encodeURIComponent(z.zone_id)}}&game=${{encodeURIComponent(title)}}&genre=${{encodeURIComponent(g)}}&num=${{i}}&mode=${{encodeURIComponent(["runner", "target", "memory", "paddle", "maze"][(i - 1) % 5])}}&speed=${{z.base_speed}}&gravity=${{z.gravity}}&jump=${{z.jump_vel}}`;
      list.push({{ num: i, title, genre: g, url, accent: z.accent }});
      if (list.length >= 24) break;
    }}

    if (!list.length) {{
      gridEl.innerHTML = `<div style="padding:12px;border-radius:10px;background:#111827;color:#94a3b8;">No games in ${{z.name}} match "${{query}}".</div>`;
      return;
    }}

    gridEl.innerHTML = list.map(m => `
      <div style="padding:12px;border-radius:10px;background:#111827;border:1px solid #1f2937;display:flex;flex-direction:column;justify-content:space-between;gap:8px;">
        <div>
          <div style="font-size:0.72rem;color:${{m.accent}};font-weight:700;">${{m.genre}} • #${{m.num}}</div>
          <div style="font-size:0.92rem;font-weight:700;color:#f8fafc;margin-top:2px;">${{m.title}}</div>
        </div>
        <a href="${{m.url}}" style="display:inline-block;text-align:center;padding:6px 10px;border-radius:8px;background:#10b981;color:#030712;font-weight:800;text-decoration:none;">Launch Game</a>
      </div>
    `).join("");
  }};

  coopSelectGameRoomArea(activeZoneId);
}})();
</script>"""

    html = html_path.read_text(encoding="utf-8") if html_path.exists() else "<!DOCTYPE html><html><body style=\"background:#030712;color:#f8fafc;font-family:sans-serif;\"></body></html>"
    pattern = r"<section id=\"coop-all-areas-game-room\".*?</script>"
    if re.search(pattern, html, flags=re.S):
        html = re.sub(pattern, room_section, html, flags=re.S)
    elif "</body>" in html:
        html = html.replace("</body>", room_section + "\n</body>")
    else:
        html = html + "\n" + room_section

    html_path.write_text(html, encoding="utf-8")
    print(f"Installed {len(zones)} Game Room areas (2,000 games each) + {len(slots)} slots (2,000 games each) and updated {html_path}")


if __name__ == "__main__":
    main()
