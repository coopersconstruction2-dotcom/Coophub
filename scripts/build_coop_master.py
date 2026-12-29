import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
OUT_HTML = Path("/data/data/com.termux/files/home/coop/out/coop_master.html")
DL_HTML = Path("/sdcard/Download/coop_master.html")
HERB_OUT = Path("/data/data/com.termux/files/home/coop/out/herbs_wellness_mastery.html")
HERB_DL = Path("/sdcard/Download/herbs_wellness_mastery.html")
OUT_HTML.parent.mkdir(parents=True, exist_ok=True)

now = datetime.now(timezone.utc).isoformat()
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

cols = {r["name"] for r in conn.execute("PRAGMA table_info(creator_posts)").fetchall()}
if "vibe_mode" not in cols:
    conn.execute("ALTER TABLE creator_posts ADD COLUMN vibe_mode TEXT NOT NULL DEFAULT 'all_in_one'")

conn.execute(
    """
    CREATE TABLE IF NOT EXISTS vendor_plugins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hub_slug TEXT NOT NULL,
        business_name TEXT NOT NULL,
        promo_offer TEXT NOT NULL DEFAULT '',
        contact_info TEXT NOT NULL DEFAULT '',
        preferred_rail TEXT NOT NULL DEFAULT 'cash_app',
        status TEXT NOT NULL DEFAULT 'active',
        created_at TEXT NOT NULL
    )
    """
)

extra_hubs = [
    ("herbs-wellness-hub", "Herbs & Wellness Mastery Hub", "Everyday herbs, teas, routines & top-to-bottom wellness", 10.0),
    ("business-doors-hub", "Business & Vendor Doors Hub", "Plug-in vendors, partnerships, promos & opportunity board", 10.0),
]

for slug, name, focus, cut_pct in extra_hubs:
    if not conn.execute("SELECT id FROM food_hubs WHERE slug = ?", (slug,)).fetchone():
        conn.execute(
            "INSERT INTO food_hubs (slug, name, focus, platform_cut_pct, accepted_rails, status, created_at) VALUES (?, ?, ?, ?, 'cash_app,paypal,echeck', 'active', ?)",
            (slug, name, focus, cut_pct, now),
        )

starter_posts = [
    ("herbs-wellness-hub", None, "Coop Herbal Desk", "pulse_thread", "guides/herbs_top_to_bottom.md",
     "Herbs & Wellness Mastery: everyday roots, leaves, infusions, and daily balance from top to bottom.", 0, 0, "tracking", "wellness_herbs"),
    ("business-doors-hub", None, "Coop Doors & Vendors", "short_clip", "media/vendor_plug_in.mp4",
     "Plug in your spot, service, or craft - open doors with community reach, live promo, and clear payment rails.", 1, 0, "tracking", "business_doors"),
    ("taco-street-hub", None, "Coop Family & Crew", "photo_drop", "media/family_crew_table.jpg",
     "Family, friends & everyday life: bring your people together, share local spots, and keep life moving.", 0, 0, "tracking", "family_life"),
]

for p in starter_posts:
    if not conn.execute("SELECT id FROM creator_posts WHERE hub_slug = ? AND caption = ?", (p[0], p[5])).fetchone():
        conn.execute(
            "INSERT INTO creator_posts (hub_slug, place_id, creator_name, media_type, media_ref, caption, is_live, verified_views, reward_status, vibe_mode, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (*p, now),
        )

if conn.execute("SELECT COUNT(*) AS c FROM vendor_plugins").fetchone()["c"] == 0:
    conn.execute(
        "INSERT INTO vendor_plugins (hub_slug, business_name, promo_offer, contact_info, preferred_rail, status, created_at) VALUES (?, ?, ?, ?, ?, 'active', ?)",
        ("business-doors-hub", "Cooper's Construction & Remodel", "Local build & remodel door-opener consults", "DFW / Coop Direct", "cash_app", now),
    )

conn.commit()
payload = json.dumps({
    "hubs": [dict(r) for r in conn.execute("SELECT * FROM food_hubs ORDER BY id").fetchall()],
    "posts": [dict(r) for r in conn.execute("SELECT * FROM creator_posts ORDER BY id DESC").fetchall()],
    "comments": [dict(r) for r in conn.execute("SELECT * FROM post_comments ORDER BY id ASC").fetchall()],
    "places": [dict(r) for r in conn.execute("SELECT * FROM places ORDER BY id").fetchall()],
    "vendors": [dict(r) for r in conn.execute("SELECT * FROM vendor_plugins ORDER BY id DESC").fetchall()],
})
conn.close()

herb_doc = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>COOP - Herbs &amp; Wellness Mastery Guide</title>
<style>
body { margin:0; font-family:system-ui,sans-serif; background:#07100c; color:#f0fdf4; padding:20px; }
.wrap { max-width:920px; margin:0 auto; display:grid; gap:16px; }
.card { background:#0f2119; border:1px solid rgba(34,197,94,.28); border-radius:20px; padding:18px; }
h1,h2 { margin:0 0 8px; }
p { margin:0 0 8px; color:#bbf7d0; line-height:1.48; }
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>COOP Herbs &amp; Wellness Mastery (Top to Bottom)</h1>
    <p>Practical educational guide covering plant preparation, everyday rhythms, and mindful habits. Educational use only; consult a licensed healthcare provider for medical decisions.</p>
  </div>
  <div class="card">
    <h2>1. Leaves, Blossoms &amp; Gentle Infusions</h2>
    <p>Pour hot water (just off a hard boil) over dried leaves or flowers, cover to hold volatile aromatics, and steep 8-12 minutes before straining.</p>
  </div>
  <div class="card">
    <h2>2. Roots, Seeds &amp; Simmered Decoctions</h2>
    <p>Denser roots, barks, and spices benefit from a gentle simmer in water for 15-25 minutes so compounds extract evenly without scorching.</p>
  </div>
  <div class="card">
    <h2>3. Top-to-Bottom Daily Routine</h2>
    <p>Anchor your day with hydration, balanced meals, steady movement, clean workspace/home habits, and restorative rest.</p>
  </div>
</div>
</body>
</html>
"""
HERB_OUT.write_text(herb_doc, encoding="utf-8")
try:
    HERB_DL.write_text(herb_doc, encoding="utf-8")
except Exception:
    pass

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>COOP - All-In-One Life, Hubs, Herbs, Vendors &amp; Feed</title>
<style>
:root {{ --bg:#06080e; --card:#101522; --card2:#171f33; --text:#f8fafc; --muted:#94a3b8; --accent:#ff4d2d; --herb:#22c55e; --door:#38bdf8; --line:rgba(255,255,255,.11); }}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding-bottom:96px; font-family:system-ui,sans-serif; color:var(--text); background:radial-gradient(circle at 12% 10%,rgba(255,77,45,.2),transparent 36%),radial-gradient(circle at 86% 14%,rgba(34,197,94,.16),transparent 38%),radial-gradient(circle at 72% 82%,rgba(56,189,248,.14),transparent 42%),var(--bg); min-height:100vh; }}
@keyframes popIn {{ from {{ opacity:0; transform:translateY(10px) scale(.99); }} to {{ opacity:1; transform:translateY(0) scale(1); }} }}
@keyframes pulseGlow {{ 0%,100% {{ box-shadow:0 0 0 0 rgba(255,77,45,.45); }} 70% {{ box-shadow:0 0 0 10px rgba(255,77,45,0); }} }}
.nav {{ position:sticky; top:0; z-index:20; backdrop-filter:blur(14px); background:rgba(6,8,14,.86); border-bottom:1px solid var(--line); padding:14px 18px; display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; align-items:center; }}
.brand {{ font-weight:900; letter-spacing:.08em; font-size:1.22rem; display:flex; align-items:center; gap:9px; }}
.dot {{ width:11px; height:11px; border-radius:999px; background:linear-gradient(135deg,var(--accent),var(--herb)); animation:pulseGlow 2.2s infinite; }}
.chip {{ font-size:.74rem; padding:4px 10px; border-radius:999px; background:var(--card2); border:1px solid var(--line); }}
.main {{ max-width:1060px; margin:0 auto; padding:18px; display:grid; gap:22px; }}
.hero {{ border-radius:26px; padding:22px; background:linear-gradient(125deg,rgba(255,77,45,.18),rgba(16,21,34,.95) 50%,rgba(34,197,94,.16)); border:1px solid var(--line); animation:popIn .35s ease both; }}
.btn {{ border:none; cursor:pointer; color:#fff; font-weight:700; font-size:.84rem; padding:10px 15px; border-radius:14px; background:linear-gradient(135deg,var(--accent),#ff7b29); box-shadow:0 8px 18px rgba(255,77,45,.25); transition:transform .15s ease,filter .15s ease; }}
.btn:hover {{ filter:brightness(1.06); transform:translateY(-1px); }}
.btn:active {{ transform:scale(.97); }}
.btn2 {{ border:1px solid var(--line); cursor:pointer; color:var(--text); font-weight:600; font-size:.82rem; padding:8px 13px; border-radius:14px; background:var(--card2); transition:transform .15s ease,border-color .15s ease; text-decoration:none; display:inline-flex; align-items:center; }}
.btn2:hover {{ border-color:rgba(255,255,255,.28); transform:translateY(-1px); }}
.btn2:active {{ transform:scale(.97); }}
.btn2.active {{ background:linear-gradient(135deg,var(--herb),#059669); border-color:transparent; }}
.search-in {{ background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:13px; padding:9px 13px; font-size:.86rem; min-width:210px; flex:1 1 210px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(225px,1fr)); gap:12px; }}
.hub {{ border-radius:22px 8px 22px 8px; padding:15px; background:var(--card); border:1px solid var(--line); cursor:pointer; transition:transform .2s ease,border-color .2s ease; }}
.hub:nth-child(even) {{ border-radius:8px 22px 8px 22px; }}
.hub:hover {{ transform:translateY(-3px); }}
.hub.sel {{ border-color:var(--door); background:var(--card2); }}
.info-card {{ border-radius:18px; padding:15px; background:var(--card); border:1px solid var(--line); display:grid; gap:6px; animation:popIn .3s ease both; }}
.post {{ border-radius:20px; padding:16px; background:var(--card); border:1px solid var(--line); display:grid; gap:10px; animation:popIn .28s ease both; }}
.comments {{ display:none; flex-direction:column; gap:8px; margin-top:6px; }}
.comments.open {{ display:flex; }}
.cbox {{ padding:9px 12px; border-radius:11px; background:var(--card2); font-size:.84rem; }}
.dock {{ position:fixed; left:0; right:0; bottom:0; z-index:30; backdrop-filter:blur(16px); background:rgba(8,11,20,.92); border-top:1px solid var(--line); padding:10px 18px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }}
</style>
</head>
<body>
<header class="nav">
  <div class="brand"><span class="dot"></span>COOP</div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <span class="chip" id="sumChip">Loading...</span>
    <span class="chip">Cash App · PayPal · eCheck</span>
  </div>
</header>
<main class="main">
  <section class="hero">
    <h1 style="margin:0 0 8px;">Family, Friends, Business Doors, Herbs &amp; Unified Feed</h1>
    <p style="margin:0 0 14px;color:var(--muted);">One page built to bring people together, open business &amp; vendor doors, share top-to-bottom herbal wellness, and play beats while you browse.</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap;">
      <button class="btn" id="playBtn" onclick="toggleAudio()">Play Music</button>
      <a class="btn2" href="herbs_wellness_mastery.html">Open Herbs Guide</a>
      <a class="btn2" href="coop_deal_sheet.html">Open Deal Sheet</a>
      <button class="btn2" onclick="resetAll()">Reset Filters</button>
    </div>
  </section>

  <section>
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Plug-In Hubs</h2>
    <div class="grid" id="hubs"></div>
  </section>

  <section>
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Family, Crew &amp; Everyday Life</h2>
    <div class="grid" id="lifeGrid"></div>
  </section>

  <section>
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Herbs &amp; Wellness Mastery Desk</h2>
    <div class="grid" id="herbsGrid"></div>
  </section>

  <section>
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
      <h2 style="margin:0;font-size:1.1rem;">Plug-In Vendors &amp; Open Doors</h2>
      <div style="display:flex;gap:6px;flex-wrap:wrap;" id="railBar">
        <button class="btn2 active" data-r="all">All Rails</button>
        <button class="btn2" data-r="cash_app">Cash App</button>
        <button class="btn2" data-r="paypal">PayPal</button>
        <button class="btn2" data-r="echeck">eCheck</button>
      </div>
    </div>
    <div class="grid" id="vendorsGrid"></div>
  </section>

  <section>
    <h2 style="margin:0 0 10px;font-size:1.1rem;">Unified Stream</h2>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;align-items:center;" id="modes">
      <button class="btn2 active" data-m="all">All</button>
      <button class="btn2" data-m="short_clip">Clips</button>
      <button class="btn2" data-m="visual_spot">Visuals</button>
      <button class="btn2" data-m="live_pulse">Pulse</button>
      <button class="btn2" data-m="family_life">Family &amp; Life</button>
      <button class="btn2" data-m="wellness_herbs">Herbs &amp; Wellness</button>
      <button class="btn2" data-m="business_doors">Business Doors</button>
      <input class="search-in" id="qInput" type="search" placeholder="Search captions, hubs, creators..." oninput="render()" />
    </div>
    <div style="display:grid;gap:12px;" id="feed"></div>
  </section>
</main>
<div class="dock">
  <div id="beatName" style="font-weight:700;font-size:.86rem;">Beat 1: Coop Smooth Groove</div>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <button class="btn" id="dockBtn" onclick="toggleAudio()">Play Music</button>
    <button class="btn2" onclick="nextBeat()">Next Beat</button>
    <input type="range" min="0" max="1" step="0.05" value="0.25" onchange="setVol(this.value)" />
  </div>
</div>
<script>
const DATA = {payload};
const LIFE_CARDS = [
  {{ title:"Family & Crew Outings", desc:"Plan hangouts, meal runs & weekend stops with the whole circle.", tag:"Real Connection" }},
  {{ title:"Everyday Life & Problem-Solving", desc:"Practical steps, local tips & direct support without app-hopping.", tag:"Daily Help" }},
  {{ title:"Open Doors & Community Wins", desc:"Turn skills, spots & ideas into real opportunities for everyone.", tag:"Growth" }}
];
const HERB_GUIDES = [
  {{ title:"Leaf & Flower Infusions", prep:"Steep covered in hot water (not boiling) for 8-12 min.", note:"Great for daily calm, unwind & gentle aromatic sipping." }},
  {{ title:"Root & Bark Decoctions", prep:"Simmer gently for 15-25 min to extract deeper plant notes.", note:"Foundational kitchen & wellness staples; keep prep clean and labeled." }},
  {{ title:"Daily Rhythm & Consistency", prep:"Pair morning hydration, food, movement & evening wind-down.", note:"Educational wellness framework; consult a licensed clinician for medical needs." }}
];
let selHub = null, selMode = "all", selRail = "all";
document.getElementById("sumChip").textContent = `${{DATA.hubs.length}} Hubs · ${{DATA.posts.length}} Posts · ${{DATA.vendors.length}} Vendors`;
function resetAll() {{
  selHub = null; selMode = "all"; selRail = "all";
  document.getElementById("qInput").value = "";
  document.querySelectorAll("#modes .btn2").forEach(b=>b.classList.toggle("active",b.dataset.m==="all"));
  document.querySelectorAll("#railBar .btn2").forEach(b=>b.classList.toggle("active",b.dataset.r==="all"));
  renderCards(); render();
}}
function renderCards() {{
  const lEl = document.getElementById("lifeGrid"); lEl.innerHTML = "";
  LIFE_CARDS.forEach(c => {{
    const d = document.createElement("div"); d.className = "info-card";
    d.innerHTML = `<div style="font-weight:800;color:#7dd3fc;">${{c.title}}</div><div style="font-size:.82rem;color:var(--muted);">${{c.desc}}</div><span class="chip" style="width:fit-content;">${{c.tag}}</span>`;
    lEl.appendChild(d);
  }});
  const hEl = document.getElementById("herbsGrid"); hEl.innerHTML = "";
  HERB_GUIDES.forEach(x => {{
    const d = document.createElement("div"); d.className = "info-card"; d.style.borderColor = "rgba(34,197,94,.28)";
    d.innerHTML = `<div style="font-weight:800;color:#86efac;">${{x.title}}</div><div style="font-size:.82rem;"><strong>Prep:</strong> ${{x.prep}}</div><div style="color:var(--muted);font-size:.79rem;">${{x.note}}</div>`;
    hEl.appendChild(d);
  }});
  const vEl = document.getElementById("vendorsGrid"); vEl.innerHTML = "";
  const vList = DATA.vendors.filter(v => (selRail === "all" || v.preferred_rail === selRail) && (!selHub || v.hub_slug === selHub));
  if (!vList.length) {{ vEl.innerHTML = `<div class="info-card">No vendors for this hub/rail filter.</div>`; }}
  vList.forEach(v => {{
    const d = document.createElement("div"); d.className = "info-card"; d.style.borderColor = "rgba(255,77,45,.28)";
    d.innerHTML = `<div style="font-weight:800;">${{v.business_name}}</div><div style="font-size:.82rem;color:var(--muted);">${{v.promo_offer}}</div><div style="font-size:.78rem;">Hub: <code>${{v.hub_slug}}</code> · Rail: <strong>${{v.preferred_rail}}</strong></div>`;
    vEl.appendChild(d);
  }});
}}
function render() {{
  const hEl = document.getElementById("hubs"); hEl.innerHTML = "";
  DATA.hubs.forEach(h => {{
    const d = document.createElement("div");
    d.className = "hub" + (selHub === h.slug ? " sel" : "");
    d.innerHTML = `<div style="font-weight:800;margin-bottom:4px;">${{h.name}}</div><div style="color:var(--muted);font-size:.8rem;margin-bottom:8px;">${{h.focus}}</div><span class="chip">${{h.platform_cut_pct}}% Cut</span>`;
    d.onclick = () => {{ selHub = selHub === h.slug ? null : h.slug; renderCards(); render(); }};
    hEl.appendChild(d);
  }});
  const q = (document.getElementById("qInput").value || "").trim().toLowerCase();
  const fEl = document.getElementById("feed"); fEl.innerHTML = "";
  const items = DATA.posts.filter(p => {{
    const okH = !selHub || p.hub_slug === selHub;
    const okM = selMode === "all" || p.vibe_mode === selMode;
    const hay = `${{p.creator_name}} ${{p.hub_slug||""}} ${{p.vibe_mode}} ${{p.caption}}`.toLowerCase();
    const okQ = !q || hay.includes(q);
    return okH && okM && okQ;
  }});
  if (!items.length) {{ fEl.innerHTML = `<div class="post">No posts match this filter yet.</div>`; return; }}
  items.forEach(p => {{
    const cs = DATA.comments.filter(c => c.post_id === p.id);
    const art = document.createElement("article"); art.className = "post";
    art.innerHTML = `<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;"><div><strong>${{p.creator_name}}</strong> <span class="chip">${{p.hub_slug||"general"}}</span> <span class="chip">${{p.vibe_mode}}</span></div><span class="chip">${{p.is_live?"LIVE":p.media_type}}</span></div><div>${{p.caption}}</div><div style="color:var(--muted);font-size:.8rem;">Ref: <code>${{p.media_ref}}</code> · Views: <strong>${{p.verified_views}}</strong> · Status: <strong>${{p.reward_status}}</strong></div><div><button class="btn2" onclick="openC(${{p.id}})">Comments (${{cs.length}})</button></div><div class="comments" id="c-${{p.id}}">${{cs.length?cs.map(c=>`<div class="cbox"><strong>${{c.author_name}}:</strong> ${{c.comment_text}}</div>`).join(""):`<div class="cbox">No comments yet.</div>`}}</div>`;
    fEl.appendChild(art);
  }});
}}
function openC(id) {{ const n = document.getElementById("c-"+id); if(n) n.classList.toggle("open"); }}
document.querySelectorAll("#modes .btn2").forEach(b => {{ b.onclick = () => {{ document.querySelectorAll("#modes .btn2").forEach(x=>x.classList.remove("active")); b.classList.add("active"); selMode = b.dataset.m; render(); }}; }});
document.querySelectorAll("#railBar .btn2").forEach(b => {{ b.onclick = () => {{ document.querySelectorAll("#railBar .btn2").forEach(x=>x.classList.remove("active")); b.classList.add("active"); selRail = b.dataset.r; renderCards(); }}; }});
const BEATS = [
  {{ name:"Beat 1: Coop Smooth Groove", n:[110,130.81,146.83,196], ms:330 }},
  {{ name:"Beat 2: Herbal & Chill Flow", n:[130.81,164.81,196,246.94], ms:400 }},
  {{ name:"Beat 3: Doors Open Bounce", n:[98,123.47,146.83,164.81], ms:270 }},
  {{ name:"Beat 4: Family & Crew Vibe", n:[146.83,174.61,220,261.63], ms:350 }}
];
let bI=0, on=false, ac=null, gn=null, tm=null, st=0;
function initA(){{ if(!ac){{ const C=window.AudioContext||window.webkitAudioContext; ac=new C(); gn=ac.createGain(); gn.gain.value=0.25; gn.connect(ac.destination); }} if(ac.state==="suspended") ac.resume(); }}
function note(){{ if(!on||!ac)return; const b=BEATS[bI], f=b.n[st++%b.n.length], o=ac.createOscillator(), e=ac.createGain(); o.type=bI%2===0?"sine":"triangle"; o.frequency.setValueAtTime(f,ac.currentTime); e.gain.setValueAtTime(.001,ac.currentTime); e.gain.exponentialRampToValueAtTime(.35,ac.currentTime+.03); e.gain.exponentialRampToValueAtTime(.001,ac.currentTime+(b.ms/1000)*.9); o.connect(e); e.connect(gn); o.start(); o.stop(ac.currentTime+b.ms/1000); }}
function toggleAudio(){{ initA(); on=!on; clearInterval(tm); const lbl=on?"Pause Music":"Play Music"; document.getElementById("playBtn").textContent=lbl; document.getElementById("dockBtn").textContent=lbl; if(on){{ note(); tm=setInterval(note,BEATS[bI].ms); }} }}
function nextBeat(){{ bI=(bI+1)%BEATS.length; st=0; document.getElementById("beatName").textContent=BEATS[bI].name; if(on){{ clearInterval(tm); note(); tm=setInterval(note,BEATS[bI].ms); }} }}
function setVol(v){{ if(gn) gn.gain.value=parseFloat(v); }}
renderCards();
render();
</script>
</body>
</html>
"""
OUT_HTML.write_text(html, encoding="utf-8")
try:
    DL_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} and copied to {DL_HTML}")
except Exception as e:
    print(f"Built {OUT_HTML} (Download skipped: {e})")
