import sys
sys.path.insert(0, "/data/data/com.termux/files/home/coop/scripts")
from coop_services_helper import load_services_payload
import json
import sqlite3
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
OUT_HTML = Path("/data/data/com.termux/files/home/coop/out/coop_showcase.html")
OUT_HTML.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

hubs = [dict(r) for r in conn.execute("SELECT * FROM food_hubs ORDER BY id").fetchall()]
posts = [dict(r) for r in conn.execute("SELECT * FROM creator_posts ORDER BY id DESC").fetchall()]
comments = [dict(r) for r in conn.execute("SELECT * FROM post_comments ORDER BY id ASC").fetchall()]
places = [dict(r) for r in conn.execute("SELECT * FROM places ORDER BY id").fetchall()]
conn.close()

services = load_services_payload()
payload = json.dumps({
    "hubs": hubs,
    "posts": posts,
    "comments": comments,
    "places": places,
    "service_tiers": services["service_tiers"],
    "total_cable_star": services["total_cable_star"],
})

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>COOP - Hubs, Unified Feed & Sound Deck</title>
  <style>
    :root {{
      --bg: #07090f;
      --panel: #111624;
      --panel-2: #182034;
      --ink: #f8fafc;
      --muted: #94a3b8;
      --fire: #ff4d2d;
      --gold: #f59e0b;
      --mint: #10b981;
      --violet: #8b5cf6;
      --line: rgba(255, 255, 255, 0.1);
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      padding-bottom: 96px;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at 12% 8%, rgba(255, 77, 45, 0.18), transparent 36%),
        radial-gradient(circle at 88% 14%, rgba(139, 92, 246, 0.18), transparent 40%),
        radial-gradient(circle at 50% 85%, rgba(16, 185, 129, 0.12), transparent 45%),
        var(--bg);
      min-height: 100vh;
      overflow-x: hidden;
    }}

    @keyframes floatSlow {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}

    @keyframes pulseRing {{
      0% {{ box-shadow: 0 0 0 0 rgba(255, 77, 45, 0.55); }}
      70% {{ box-shadow: 0 0 0 10px rgba(255, 77, 45, 0); }}
      100% {{ box-shadow: 0 0 0 0 rgba(255, 77, 45, 0); }}
    }}

    @keyframes cardEnter {{
      from {{ opacity: 0; transform: translateY(14px) scale(0.985); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 30;
      backdrop-filter: blur(16px);
      background: rgba(7, 9, 15, 0.82);
      border-bottom: 1px solid var(--line);
      padding: 14px 20px;
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
    }}

    .logo {{
      font-size: 1.3rem;
      font-weight: 900;
      letter-spacing: 0.08em;
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .logo-mark {{
      width: 14px;
      height: 14px;
      border-radius: 4px;
      transform: rotate(45deg);
      background: linear-gradient(135deg, var(--fire), var(--gold));
      animation: pulseRing 2.2s infinite;
    }}

    .badge {{
      font-size: 0.74rem;
      padding: 5px 11px;
      border-radius: 999px;
      background: var(--panel-2);
      border: 1px solid var(--line);
      color: #e2e8f0;
    }}

    .wrap {{
      max-width: 1060px;
      margin: 0 auto;
      padding: 22px 18px;
      display: grid;
      gap: 24px;
    }}

    .hero {{
      position: relative;
      border-radius: 26px;
      padding: 24px;
      background: linear-gradient(125deg, rgba(255, 77, 45, 0.16), rgba(17, 22, 36, 0.92) 45%, rgba(139, 92, 246, 0.16));
      border: 1px solid var(--line);
      overflow: hidden;
      animation: cardEnter 0.4s ease both;
    }}

    .hero h1 {{
      margin: 0 0 8px;
      font-size: clamp(1.5rem, 3.2vw, 2.25rem);
      line-height: 1.12;
      letter-spacing: -0.02em;
    }}

    .hero p {{
      margin: 0 0 18px;
      color: var(--muted);
      max-width: 68ch;
      font-size: 0.95rem;
      line-height: 1.5;
    }}

    /* Custom Boss Buttons */
    .boss-btn {{
      position: relative;
      border: none;
      cursor: pointer;
      color: #fff;
      font-weight: 700;
      font-size: 0.86rem;
      padding: 10px 16px;
      border-radius: 14px;
      background: linear-gradient(135deg, var(--fire), #ff7b29);
      box-shadow: 0 8px 22px rgba(255, 77, 45, 0.28);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease, filter 0.18s ease;
    }}

    .boss-btn:hover {{
      transform: translateY(-2px) scale(1.015);
      box-shadow: 0 12px 26px rgba(255, 77, 45, 0.38);
      filter: brightness(1.06);
    }}

    .boss-btn:active {{
      transform: translateY(1px) scale(0.97);
    }}

    .ghost-btn {{
      border: 1px solid var(--line);
      cursor: pointer;
      color: var(--ink);
      font-weight: 600;
      font-size: 0.84rem;
      padding: 9px 14px;
      border-radius: 14px;
      background: rgba(24, 32, 52, 0.82);
      transition: transform 0.18s ease, border-color 0.18s ease, background 0.18s ease;
    }}

    .ghost-btn:hover {{
      transform: translateY(-2px);
      border-color: rgba(255, 255, 255, 0.28);
      background: rgba(34, 45, 72, 0.95);
    }}

    .ghost-btn:active {{
      transform: translateY(1px) scale(0.97);
    }}

    .ghost-btn.active {{
      background: linear-gradient(135deg, var(--violet), #ec4899);
      border-color: transparent;
      color: #fff;
    }}

    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 12px;
    }}

    .section-head h2 {{
      margin: 0;
      font-size: 1.15rem;
      letter-spacing: -0.01em;
    }}

    /* Non-typical staggered/angled hub cards */
    .hubs-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 14px;
    }}

    .hub-tile {{
      border-radius: 22px 8px 22px 8px;
      padding: 16px;
      background: var(--panel);
      border: 1px solid var(--line);
      cursor: pointer;
      transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.24s ease, background 0.24s ease;
    }}

    .hub-tile:nth-child(even) {{
      border-radius: 8px 22px 8px 22px;
    }}

    .hub-tile:hover {{
      transform: translateY(-4px);
      border-color: rgba(245, 158, 11, 0.55);
    }}

    .hub-tile.selected {{
      background: linear-gradient(155deg, rgba(245, 158, 11, 0.18), var(--panel-2));
      border-color: var(--gold);
    }}

    .hub-name {{ font-weight: 800; font-size: 1rem; margin-bottom: 6px; }}
    .hub-desc {{ color: var(--muted); font-size: 0.82rem; line-height: 1.4; margin-bottom: 12px; }}
    .hub-cut {{
      display: inline-block;
      font-size: 0.74rem;
      font-weight: 700;
      color: var(--gold);
      background: rgba(245, 158, 11, 0.12);
      padding: 4px 9px;
      border-radius: 999px;
    }}

    .filter-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }}

    .feed-stack {{
      display: grid;
      gap: 16px;
    }}

    .stream-card {{
      border-radius: 24px;
      padding: 18px;
      background: linear-gradient(180deg, rgba(24, 32, 52, 0.78), rgba(17, 22, 36, 0.95));
      border: 1px solid var(--line);
      animation: cardEnter 0.32s ease both;
    }}

    .stream-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}

    .live-pill {{
      background: rgba(255, 77, 45, 0.18);
      color: #ff8a75;
      border: 1px solid rgba(255, 77, 45, 0.5);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 800;
      letter-spacing: 0.06em;
      animation: pulseRing 2s infinite;
    }}

    .stage {{
      margin: 14px 0;
      padding: 16px;
      border-radius: 18px;
      background: rgba(7, 9, 15, 0.65);
      border: 1px solid rgba(255, 255, 255, 0.06);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}

    .thread-panel {{
      margin-top: 14px;
      padding-top: 14px;
      border-top: 1px solid var(--line);
      display: none;
      gap: 10px;
      flex-direction: column;
    }}

    .thread-panel.open {{ display: flex; }}

    .comment-bubble {{
      background: var(--panel-2);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 10px 13px;
      font-size: 0.85rem;
    }}

    .comment-form {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .comment-input {{
      flex: 1 1 220px;
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 9px 12px;
      font-size: 0.85rem;
    }}

    /* Bottom Boss Music Dock */
    .music-dock {{
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 40;
      backdrop-filter: blur(18px);
      background: rgba(10, 14, 24, 0.9);
      border-top: 1px solid var(--line);
      padding: 10px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }}

    .track-info {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}

    .eq-bars {{
      display: flex;
      align-items: flex-end;
      gap: 3px;
      height: 18px;
    }}

    .eq-bars span {{
      width: 3px;
      height: 6px;
      border-radius: 3px;
      background: var(--mint);
      transition: height 0.2s ease;
    }}

    .playing .eq-bars span:nth-child(1) {{ height: 16px; animation: floatSlow 0.6s infinite; }}
    .playing .eq-bars span:nth-child(2) {{ height: 11px; animation: floatSlow 0.45s infinite; }}
    .playing .eq-bars span:nth-child(3) {{ height: 18px; animation: floatSlow 0.7s infinite; }}
    .playing .eq-bars span:nth-child(4) {{ height: 9px; animation: floatSlow 0.5s infinite; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="logo"><span class="logo-mark"></span>COOP</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
      <span class="badge" id="statsBadge">Loading...</span>
      <span class="badge">Rails: Cash App · PayPal · eCheck</span>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <h1>Plug-In Hubs, Unified Feed &amp; Sound - All on One Page</h1>
      <p>Built to combine local community, visual spot drops, fast short-form momentum, and real-time pulse threads into one cohesive page-with plug-in food hubs and built-in music while you browse.</p>
      <div style="display:flex;gap:10px;flex-wrap:wrap;">
        <button class="boss-btn" onclick="toggleMusic()">Toggle Page Music</button>
        <button class="ghost-btn" onclick="resetFilters()">Show All Hubs &amp; Feed</button>
      </div>
    </section>

    <section>
      <div class="section-head">
        <h2>Plug-In Food Hubs</h2>
        <span class="badge">Click a hub to filter stream</span>
      </div>
      <div class="hubs-grid" id="hubsGrid"></div>
    </section>

    <section>
      <div class="section-head">
        <h2>Unified Social &amp; Spot Stream</h2>
        <span class="badge">Clips · Visuals · Live · Pulse</span>
      </div>
      <div class="filter-row" id="vibeFilters">
        <button class="ghost-btn active" data-vibe="all">Everything</button>
        <button class="ghost-btn" data-vibe="short_clip">Momentum Clips</button>
        <button class="ghost-btn" data-vibe="visual_spot">Visual Drops</button>
        <button class="ghost-btn" data-vibe="live_pulse">Live &amp; Pulse</button>
      </div>
      <div class="feed-stack" id="feedStack"></div>
    </section>
  </main>

  <div class="music-dock" id="musicDock">
    <div class="track-info">
      <div class="eq-bars"><span></span><span></span><span></span><span></span></div>
      <div>
        <div style="font-weight:700;font-size:0.88rem;" id="trackTitle">Track 1: Late Night Cruise (Synth Groove)</div>
        <div style="font-size:0.75rem;color:var(--muted);">Built-in Web Audio player · Plays smoothly while you scroll</div>
      </div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
      <button class="boss-btn" id="playBtn" onclick="toggleMusic()">Play Music</button>
      <button class="ghost-btn" onclick="nextTrack()">Next Beat</button>
      <label style="font-size:0.78rem;color:var(--muted);display:flex;align-items:center;gap:6px;">
        Vol
        <input type="range" id="volSlider" min="0" max="1" step="0.05" value="0.25" onchange="setVolume(this.value)" />
      </label>
    </div>
  </div>

  <script>
    const DATA = {payload};
    let activeHub = null;
    let activeVibe = "all";

    document.getElementById("statsBadge").textContent =
      `${{DATA.hubs.length}} Hubs · ${{DATA.posts.length}} Posts · ${{DATA.places.length}} Places`;

    function resetFilters() {{
      activeHub = null;
      activeVibe = "all";
      document.querySelectorAll("#vibeFilters .ghost-btn").forEach(b => {{
        b.classList.toggle("active", b.dataset.vibe === "all");
      }});
      renderAll();
    }}

    function renderHubs() {{
      const grid = document.getElementById("hubsGrid");
      grid.innerHTML = "";
      DATA.hubs.forEach(h => {{
        const tile = document.createElement("div");
        tile.className = "hub-tile" + (activeHub === h.slug ? " selected" : "");
        tile.innerHTML = `
          <div class="hub-name">${{h.name}}</div>
          <div class="hub-desc">${{h.focus}}</div>
          <span class="hub-cut">${{h.platform_cut_pct}}% Hub Cut · ${{h.status}}</span>
        `;
        tile.onclick = () => {{
          activeHub = activeHub === h.slug ? null : h.slug;
          renderAll();
        }};
        grid.appendChild(tile);
      }});
    }}

    function renderFeed() {{
      const stack = document.getElementById("feedStack");
      stack.innerHTML = "";
      const items = DATA.posts.filter(p => {{
        const okHub = !activeHub || p.hub_slug === activeHub;
        const okVibe = activeVibe === "all" || p.vibe_mode === activeVibe;
        return okHub && okVibe;
      }});

      if (!items.length) {{
        stack.innerHTML = `<div class="stream-card">No posts match this filter yet.</div>`;
        return;
      }}

      items.forEach(p => {{
        const pComments = DATA.comments.filter(c => c.post_id === p.id);
        const card = document.createElement("article");
        card.className = "stream-card";
        card.innerHTML = `
          <div class="stream-top">
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <strong>${{p.creator_name}}</strong>
              <span class="badge">${{p.hub_slug || "general"}}</span>
              <span class="badge">${{p.vibe_mode}}</span>
            </div>
            ${{p.is_live ? `<span class="live-pill">LIVE NOW</span>` : `<span class="badge">${{p.media_type}}</span>`}}
          </div>
          <p style="margin:12px 0 0;font-size:0.98rem;line-height:1.45;">${{p.caption}}</p>
          <div class="stage">
            <div style="font-size:0.82rem;color:var(--muted);">
              Media: <code>${{p.media_ref}}</code> · Verified Views: <strong style="color:var(--ink);">${{p.verified_views}}</strong> · Reward: <strong style="color:var(--mint);">${{p.reward_status}}</strong>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="ghost-btn" onclick="toggleThread(${{p.id}})">Comments &amp; Chat (${{pComments.length}})</button>
            </div>
          </div>
          <div class="thread-panel" id="thread-${{p.id}}">
            <div id="comment-list-${{p.id}}" style="display:flex;flex-direction:column;gap:8px;">
              ${{pComments.length ? pComments.map(c => `<div class="comment-bubble"><strong>${{c.author_name}}:</strong>${{c.comment_text}}</div>`).join("") : `<div class="comment-bubble">Start the conversation on this post.</div>`}}
            </div>
            <form class="comment-form" onsubmit="addComment(event, ${{p.id}})">
              <input class="comment-input" type="text" placeholder="Drop a comment or live reaction..." required />
              <button class="boss-btn" type="submit">Post</button>
            </form>
          </div>
        `;
        stack.appendChild(card);
      }});
    }}

    function toggleThread(id) {{
      const panel = document.getElementById("thread-" + id);
      if (panel) panel.classList.toggle("open");
    }}

    function addComment(ev, postId) {{
      ev.preventDefault();
      const input = ev.target.querySelector("input");
      const text = input.value.trim();
      if (!text) return;
      DATA.comments.push({{ post_id: postId, author_name: "You", comment_text: text }});
      input.value = "";
      renderFeed();
      const panel = document.getElementById("thread-" + postId);
      if (panel) panel.classList.add("open");
    }}

    document.querySelectorAll("#vibeFilters .ghost-btn").forEach(btn => {{
      btn.onclick = () => {{
        document.querySelectorAll("#vibeFilters .ghost-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeVibe = btn.dataset.vibe;
        renderFeed();
      }};
    }});

    // Built-in Web Audio Groove Generator (no external audio files needed)
    const TRACKS = [
      {{ name: "Track 1: Late Night Cruise (Synth Groove)", notes: [110, 130.81, 146.83, 164.81, 196.0], tempoMs: 320 }},
      {{ name: "Track 2: Street Drop Bounce (Bass & Pulse)", notes: [98.0, 123.47, 146.83, 130.81, 164.81], tempoMs: 260 }},
      {{ name: "Track 3: Smooth Lounge Drift (Warm Pad)", notes: [130.81, 1
cp /data/data/com.termux/files/home/coop/out/coop_showcase.html /sdcard/Download/coop_showcase.html
cat <<'EOF' > /data/data/com.termux/files/home/coop/scripts/build_coop_master.py
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
OUT_HTML = Path("/data/data/com.termux/files/home/coop/out/coop_master.html")
DL_HTML = Path("/sdcard/Download/coop_master.html")
OUT_HTML.parent.mkdir(parents=True, exist_ok=True)

now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

cols = {r["name"] for r in conn.execute("PRAGMA table_info(creator_posts)").fetchall()}
if "vibe_mode" not in cols:
    conn.execute("ALTER TABLE creator_posts ADD COLUMN vibe_mode TEXT NOT NULL DEFAULT 'all_in_one'")

extra_hubs = [
    ("herbs-wellness-hub", "Herbs & Wellness Mastery Hub", "Everyday herbs, teas, routines & top-to-bottom wellness", 10.0),
    ("business-doors-hub", "Business & Vendor Doors Hub", "Plug-in vendors, partnerships, promos & opportunity board", 10.0),
]

for slug, name, focus, cut_pct in extra_hubs:
    if not conn.execute("SELECT id FROM food_hubs WHERE slug = ?", (slug,)).fetchone():
        conn.execute(
            """
            INSERT INTO food_hubs (slug, name, focus, platform_cut_pct, accepted_rails, status, created_at)
            VALUES (?, ?, ?, ?, 'cash_app,paypal,echeck', 'active', ?)
            """,
            (slug, name, focus, cut_pct, now),
        )

starter_posts = [
    (
        "herbs-wellness-hub",
        None,
        "Coop Herbal Desk",
        "pulse_thread",
        "guides/herbs_top_to_bottom.md",
        "Herbs & Wellness Mastery: everyday roots, leaves, infusions, and daily balance-built to help people learn from top to bottom.",
        0,
        0,
        "tracking",
        "wellness_herbs",
    ),
    (
        "business-doors-hub",
        None,
        "Coop Doors & Vendors",
        "short_clip",
        "media/vendor_plug_in.mp4",
        "Plug in your spot, service, or craft-open doors with community reach, live promo, and clear payment rails.",
        1,
        0,
        "tracking",
        "business_doors",
    ),
]

for p in starter_posts:
    exists = conn.execute(
        "SELECT id FROM creator_posts WHERE hub_slug = ? AND caption = ?",
        (p[0], p[5]),
    ).fetchone()
    if not exists:
        conn.execute(
            """
            INSERT INTO creator_posts (
                hub_slug, place_id, creator_name, media_type, media_ref,
                caption, is_live, verified_views, reward_status, vibe_mode, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*p, now),
        )

conn.commit()

hubs = [dict(r) for r in conn.execute("SELECT * FROM food_hubs ORDER BY id").fetchall()]
posts = [dict(r) for r in conn.execute("SELECT * FROM creator_posts ORDER BY id DESC").fetchall()]
comments = [dict(r) for r in conn.execute("SELECT * FROM post_comments ORDER BY id ASC").fetchall()]
places = [dict(r) for r in conn.execute("SELECT * FROM places ORDER BY id").fetchall()]
conn.close()

payload = json.dumps({
    "hubs": hubs,
    "posts": posts,
    "comments": comments,
    "places": places,
})

html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>COOP - All-In-One Life, Hubs, Herbs, Business &amp; Feed</title>
  <style>
    :root {
      --bg: #06080e;
      --card: #101522;
      --card-2: #171f33;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #ff4d2d;
      --gold: #f59e0b;
      --herb: #22c55e;
      --door: #38bdf8;
      --line: rgba(255, 255, 255, 0.11);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding-bottom: 98px;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at 10% 10%, rgba(255, 77, 45, 0.18), transparent 36%),
        radial-gradient(circle at 85% 12%, rgba(34, 197, 94, 0.15), transparent 38%),
        radial-gradient(circle at 75% 80%, rgba(56, 189, 248, 0.14), transparent 42%),
        var(--bg);
      min-height: 100vh;
    }
    @keyframes riseIn {
      from { opacity: 0; transform: translateY(12px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @keyframes glowPulse {
      0%, 100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.45); }
      70% { box-shadow: 0 0 0 10px rgba(34, 197, 94, 0); }
    }
    .nav {
      position: sticky;
      top: 0;
      z-index: 30;
      backdrop-filter: blur(16px);
      background: rgba(6, 8, 14, 0.85);
      border-bottom: 1px solid var(--line);
      padding: 14px 18px;
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 900;
      letter-spacing: 0.08em;
      font-size: 1.25rem;
    }
    .orb {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--accent), var(--herb));
      animation: glowPulse 2.4s infinite;
    }
    .chip {
      font-size: 0.74rem;
      padding: 5px 11px;
      border-radius: 999px;
      background: var(--card-2);
      border: 1px solid var(--line);
      color: #e2e8f0;
    }
    .main {
      max-width: 1080px;
      margin: 0 auto;
      padding: 20px 18px;
      display: grid;
      gap: 24px;
    }
    .hero {
      border-radius: 28px;
      padding: 24px;
      background: linear-gradient(130deg, rgba(255, 77, 45, 0.16), rgba(16, 21, 34, 0.94) 48%, rgba(34, 197, 94, 0.15));
      border: 1px solid var(--line);
      animation: riseIn 0.35s ease both;
    }
    .hero h1 {
      margin: 0 0 10px;
      font-size: clamp(1.45rem, 3vw, 2.2rem);
      line-height: 1.14;
    }
    .hero p {
      margin: 0 0 18px;
      color: var(--muted);
      line-height: 1.5;
      max-width: 72ch;
    }
    .btn-primary {
      border: none;
      cursor: pointer;
      color: #fff;
      font-weight: 700;
      font-size: 0.85rem;
      padding: 10px 16px;
      border-radius: 14px;
      background: linear-gradient(135deg, var(--accent), #ff7b29);
      box-shadow: 0 8px 20px rgba(255, 77, 45, 0.25);
      transition: transform 0.16s ease, filter 0.16s ease;
    }
    .btn-primary:hover { transform: translateY(-2px); filter: brightness(1.06); }
    .btn-primary:active { transform: scale(0.97); }
    .btn-sec {
      border: 1px solid var(--line);
      cursor: pointer;
      color: var(--text);
      font-weight: 600;
      font-size: 0.84rem;
      padding: 9px 14px;
      border-radius: 14px;
      background: var(--card-2);
      transition: transform 0.16s ease, border-color 0.16s ease;
    }
    .btn-sec:hover { transform: translateY(-2px); border-color: rgba(255, 255, 255, 0.28); }
    .btn-sec:active { transform: scale(0.97); }
    .btn-sec.active {
      background: linear-gradient(135deg, var(--herb), #059669);
      border-color: transparent;
      color: #fff;
    }
    .pillars {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
    }
    .pillar-card {
      border-radius: 22px;
      padding: 16px;
      background: var(--card);
      border: 1px solid var(--line);
      animation: riseIn 0.4s ease both;
    }
    .pillar-card h3 { margin: 0 0 6px; font-size: 1rem; }
    .pillar-card p { margin: 0; color: var(--muted); font-size: 0.83rem; line-height: 1.42; }
    .hubs-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 14px;
    }
    .hub-box {
      border-radius: 24px 8px 24px 8px;
      padding: 16px;
      background: var(--card);
      border: 1px solid var(--line);
      cursor: pointer;
      transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .hub-box:nth-child(even) { border-radius: 8px 24px 8px 24px; }
    .hub-box:hover { transform: translateY(-3px); border-color: rgba(56, 189, 248, 0.55); }
    .hub-box.selected {
      background: linear-gradient(150deg, rgba(56, 189, 248, 0.16), var(--card-2));
      border-color: var(--door);
    }
    .hub-title { font-weight: 800; font-size: 0.98rem; margin-bottom: 5px; }
    .hub-focus { color: var(--muted); font-size: 0.81rem; line-height: 1.38; margin-bottom: 10px; }
    .hub-tag {
      display: inline-block;
      font-size: 0.73rem;
      font-weight: 700;
      padding: 4px 9px;
      border-radius: 999px;
      background: rgba(56, 189, 248, 0.13);
      color: #7dd3fc;
    }
    .feed-list { display: grid; gap: 14px; }
    .post-item {
      border-radius: 22px;
      padding: 18px;
      background: var(--card);
      border: 1px solid var(--line);
      animation: riseIn 0.3s ease both;
    }
    .post-head { display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; align-items: center; }
    .post-meta {
      margin: 12px 0;
      padding: 12px 14px;
      border-radius: 14px;
      background: var(--card-2);
      font-size: 0.82rem;
      color: var(--muted);
    }
    .comments { margin-top: 12px; display: none; flex-direction: column; gap: 8px; }
    .comments.open { display: flex; }
    .comment { padding: 9px 12px; border-radius: 12px; background: var(--card-2); font-size: 0.84rem; }
    .dock {
      position: fixed;
      left: 0; right: 0; bottom: 0;
      z-index: 40;
      backdrop-filter: blur(18px);
      background: rgba(8, 11, 20, 0.92);
      border-top: 1px solid var(--line);
      padding: 10px 18px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
  </style>
</head>
<body>
  <header class="nav">
    <div class="brand"><span class="orb"></span>COOP</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
      <span class="chip" id="summaryChip">Loading...</span>
      <span class="chip">Cash App · PayPal · eCheck</span>
    </div>
  </header>

  <main class="main">
    <section class="hero">
      <h1>One Platform for Family, Friends, Business Doors, Herbs &amp; Live Flow</h1>
      <p>Experience community connection, visual drops, short-form momentum, real-time talk, plug-in hubs, and herbs &amp; wellness mastery all blended into your page-with music playing right alongside you.</p>
      <div style="display:flex;gap:10px;flex-wrap:wrap;">
        <button class="btn-primary" onclick="toggleAudio()">Play / Pause Music</button>
        <button class="btn-sec" onclick="clearFilters()">Reset Filters</button>
      </div>
    </section>

    <section class="pillars">
      <div class="pillar-card">
        <h3>Family, Friends &amp; Life</h3>
        <p>Bring crew, family outings, local spots, and everyday life support together without jumping across scattered apps.</p>
      </div>
      <div class="pillar-card">
        <h3>Business &amp; Open Doors</h3>
        <p>Plug-in hubs where vendors and spots connect, promote, and track percentage cuts with verified rails.</p>
      </div>
      <div class="pillar-card">
        <h3>Herbs &amp; Wellness Mastery</h3>
        <p>Top-to-bottom herbal &amp; wellness knowledge, routines, and guides built right into the Coop experience.</p>
      </div>
    </section>

    <section>
      <h2 style="margin:0 0 12px;font-size:1.15rem;">Plug-In Hubs</h2>
      <div class="hubs-grid" id="hubGrid"></div>
    </section>

    <section>
      <h2 style="margin:0 0 10px;font-size:1.15rem;">Unified Feed, Clips, Herbs &amp; Business Pulse</h2>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;" id="modeBar">
        <button class="btn-sec active" data-mode="all">All</button>
        <button class="btn-sec" data-mode="short_clip">Clips</button>
        <button class="btn-sec" data-mode="visual_spot">Visuals</button>
        <button class="btn-sec" data-mode="live_pulse">Pulse</button>
        <button class="btn-sec" data-mode="wellness_herbs">Herbs &amp; Wellness</button>
        <button class="btn-sec" data-mode="business_doors">Business Doors</button>
      </div>
      <div class="feed-list" id="feedList"></div>
    </section>
  </main>

  <div class="dock">
    <div>
      <div style="font-weight:700;font-size:0.88rem;" id="trackLabel">Beat 1: Coop Smooth Groove</div>
      <div style="font-size:0.74rem;color:var(--muted);">Built-in Web Audio sound deck</div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
      <button class="btn-primary" id="audioBtn" onclick="toggleAudio()">Play Music</button>
      <button class="btn-sec" onclick="switchBeat()">Next Beat</button>
      <input type="range" min="0" max="1" step="0.05" value="0.25" onchange="setVol(this.value)" />
    </div>
  </div>

  <script>
    const DATA = {payload};
    let selHub = null;
    let selMode = "all";

    document.getElementById("summaryChip").textContent =
      `${DATA.hubs.length} Hubs · ${DATA.posts.length} Posts · ${DATA.places.length} Spots`;

    function clearFilters() {
      selHub = null;
      selMode = "all";
      document.querySelectorAll("#modeBar .btn-sec").forEach(b => b.classList.toggle("active", b.dataset.mode === "all"));
      renderAll();
    }

    function renderHubs() {
      const el = document.getElementById("hubGrid");
      el.innerHTML = "";
      DATA.hubs.forEach(h => {
        const box = document.createElement("div");
        box.className = "hub-box" + (selHub === h.slug ? " selected" : "");
        box.innerHTML = `
          <div class="hub-title">${h.name}</div>
          <div class="hub-focus">${h.focus}</div>
          <span class="hub-tag">${h.platform_cut_pct}% Hub Cut</span>
        `;
        box.onclick = () => { selHub = selHub === h.slug ? null : h.slug; renderAll(); };
        el.appendChild(box);
      });
    }

    function renderFeed() {
      const el = document.getElementById("feedList");
      el.innerHTML = "";
      const list = DATA.posts.filter(p => {
        const okH = !selHub || p.hub_slug === selHub;
        const okM = selMode === "all" || p.vibe_mode === selMode;
        return okH && okM;
      });
      if (!list.length) {
        el.innerHTML = `<div class="post-item">No items in this filter yet.</div>`;
        return;
      }
      list.forEach(p => {
        const pComm = DATA.comments.filter(c => c.post_id === p.id);
        const card = document.createElement("article");
        card.className = "post-item";
        card.innerHTML = `
          <div class="post-head">
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <strong>${p.creator_name}</strong>
              <span class="chip">${p.hub_slug || "general"}</span>
              <span class="chip">${p.vibe_mode}</span>
            </div>
            <span class="chip">${p.is_live ? "LIVE" : p.media_type}</span>
          </div>
          <p style="margin:10px 0 0;line-height:1.45;">${p.caption}</p>
          <div class="post-meta">
            Ref: <code>${p.media_ref}</code> · Views: <strong>${p.verified_views}</strong> · Status: <strong>${p.reward_status}</strong>
          </div>
          <button class="btn-sec" onclick="toggleComm(${p.id})">Comments (${pComm.length})</button>
          <div class="comments" id="comm-${p.id}">
            ${pComm.length ? pComm.map(c => `<div class="comment"><strong>${c.author_name}:</strong> ${c.comment_text}</div>`).join("") : `<div class="comment">No comments yet.</div>`}
          </div>
        `;
        el.appendChild(card);
      });
    }

    function toggleComm(id) {
      const node = document.getElementById("comm-" + id);
      if (node) node.classList.toggle("open");
    }

    document.querySelectorAll("#modeBar .btn-sec").forEach(btn => {
      btn.onclick = () => {
        document.querySelectorAll("#modeBar .btn-sec").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selMode = btn.dataset.mode;
        renderFeed();
      };
    });

    const BEATS = [
      { title: "Beat 1: Coop Smooth Groove", notes: [110, 130.81, 146.83, 196.0], ms: 330 },
      { title: "Beat 2: Herbal & Chill Flow", notes: [130.81, 164.81, 196.0, 246.94], ms: 400 },
      { title: "Beat 3: Doors Open Bounce", notes: [98.0, 123.47, 146.83, 164.81], ms: 270 },
    ];
    let bIdx = 0, playing = false, ctx = null, gain = null, timer = null, step = 0;

    function initCtx() {
      if (!ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        ctx = new AC();
        gain = ctx.createGain();
        gain.gain.value = 0.25;
        gain.connect(ctx.destination);
      }
      if (ctx.state === "suspended") ctx.resume();
    }

    function tickNote() {
      if (!playing || !ctx) return;
      const b = BEATS[bIdx];
      const freq = b.notes[step++ % b.notes.length];
      const osc = ctx.createOscillator();
      const env = ctx.createGain();
      osc.type = bIdx === 2 ? "triangle" : "sine";
      osc.frequency.setValueAtTime(freq, ctx.currentTime);
      env.gain.setValueAtTime(0.001, ctx.currentTime);
      env.gain.exponentialRampToValueAtTime(0.35, ctx.currentTime + 0.03);
      env.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + (b.ms / 1000) * 0.9);
      osc.connect(env);
      env.connect(gain);
      osc.start();
      osc.stop(ctx.currentTime + b.ms / 1000);
    }

    function toggleAudio() {
      initCtx();
      playing = !playing;
      clearInterval(timer);
      const btn = document.getElementById("audioBtn");
      if (playing) {
        btn.textContent = "Pause Music";
        tickNote();
        timer = setInterval(tickNote, BEATS[bIdx].ms);
      } else {
        btn.textContent = "Play Music";
      }
    }

    function switchBeat() {
      bIdx = (bIdx + 1) % BEATS.length;
      step = 0;
      document.getElementById("trackLabel").textContent = BEATS[bIdx].title;
      if (playing) {
        clearInterval(timer);
        tickNote();
        timer = setInterval(tickNote, BEATS[bIdx].ms);
      }
    }

    function setVol(v) {
      if (gain) gain.gain.value = parseFloat(v);
    }

    function renderAll() { renderHubs(); renderFeed(); }
    renderAll();
  </script>
</body>
</html>
"""

OUT_HTML.write_text(html.replace("{payload}", payload), encoding="utf-8")
try:
    DL_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} and copied to {DL_HTML}")
except Exception as e:
    print(f"Built {OUT_HTML} (Download copy skipped: {e})")
