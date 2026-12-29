import json, sqlite3
from pathlib import Path
from flask import Flask, request, jsonify, render_template_string

DB_PATH = Path.home() / "coop" / "watch_lounge" / "lounge.db"
app = Flask(__name__)

LANGS = [("en","English"),("es","Español"),("fr","Français"),("pt","Português"),("ar","العربية"),("ja","日本語"),("ko","한국어"),("hi","हिन्दी")]
TRACKS = json.dumps([{"lang":k,"label":v+" CC","src":""} for k,v in LANGS])

def db_conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db_conn() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS titles (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL,
            duration_label TEXT NOT NULL, video_url TEXT NOT NULL, tagline TEXT NOT NULL,
            creator_split_pct REAL NOT NULL DEFAULT 0.0,
            regions_label TEXT NOT NULL DEFAULT 'Global • All Countries',
            subtitles_json TEXT NOT NULL DEFAULT '[]'
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, room_key TEXT NOT NULL,
            author TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, gross_amount REAL NOT NULL,
            split_pct REAL NOT NULL DEFAULT 0.0, settled INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        cols = [r["name"] for r in db.execute("PRAGMA table_info(titles)").fetchall()]
        if "regions_label" not in cols:
            db.execute("ALTER TABLE titles ADD COLUMN regions_label TEXT NOT NULL DEFAULT 'Global • All Countries'")
        if "subtitles_json" not in cols:
            db.execute("ALTER TABLE titles ADD COLUMN subtitles_json TEXT NOT NULL DEFAULT '[]'")
        if db.execute("SELECT COUNT(*) AS c FROM titles").fetchone()["c"] == 0:
            db.executemany(
                "INSERT INTO titles (title,category,duration_label,video_url,tagline,creator_split_pct,regions_label,subtitles_json) VALUES (?,?,?,?,?,?,?,?)",
                [
                    ("Welcome to the Coop Lounge","Mini-Movie","6 min","https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4","Global premiere room—switch languages and chat worldwide.",0.0,"Worldwide • All Countries",TRACKS),
                    ("Builder Cut: Big Buck Short","Mini-Movie","10 min","https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4","International short film with multi-language tracks & live chat.",20.0,"Global • Americas / Europe / Asia / Africa",TRACKS),
                    ("Open Road & Late Nights","Featured","15 min","https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4","Cross-border visual showcase with partner split tracking.",25.0,"Global • All Countries",TRACKS),
                ],
            )
        else:
            db.execute("UPDATE titles SET subtitles_json=? WHERE subtitles_json='' OR subtitles_json='[]'",(TRACKS,))

HTML = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Coop Global Lounge</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:#10131a;color:#f3f5f8}
header{background:#171c26;padding:12px 16px;border-bottom:1px solid #283040;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
.brand{font-weight:700;color:#ff7e47}.nav a,.lb{color:#f3f5f8;background:#222938;border:1px solid #343e52;padding:6px 10px;border-radius:8px;text-decoration:none;font-size:.84rem;cursor:pointer;display:inline-block;margin:2px}
.lb.on{background:#ff7e47;color:#10131a;font-weight:700}
.wrap{max-width:1120px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1.6fr 1fr;gap:16px}
@media(max-width:840px){.wrap{grid-template-columns:1fr}}
.card{background:#161b24;border:1px solid #262e3d;border-radius:14px;padding:14px;margin-bottom:14px}
video{width:100%;border-radius:10px;background:#000;max-height:340px}
.shelf{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;margin-top:10px}
.tile{background:#1e2431;border:1px solid #30394d;border-radius:10px;padding:10px;cursor:pointer}
.chat{height:240px;overflow-y:auto;background:#10141c;border:1px solid #242c3b;border-radius:10px;padding:10px;margin-bottom:10px}
input,select,button{width:100%;padding:9px;border-radius:8px;margin-bottom:8px;font-size:.92rem}
input,select{background:#10141c;color:#fff;border:1px solid #343e52}
button{background:#ff7e47;color:#10131a;font-weight:700;border:none;cursor:pointer}
.muted{color:#aeb8ca;font-size:.86rem}
</style></head><body>
<header><div id="uiBrand" class="brand">Coop Global Watch Lounge &amp; Phone Hub</div><div><a href="#watch">Movies</a> <a href="#intl">Global Phone</a> <a href="#chat">Chat</a> <a href="#earn">Splits</a></div></header>
<div class="wrap"><div>
  <div class="card"><div id="uiLangTitle" style="font-weight:700">Language &amp; Subtitles</div><div id="langBar"></div><select id="trackSel" onchange="applyTrack()"></select></div>
  <div id="watch" class="card"><div id="tReg" class="muted">Global • All Countries</div><h3 id="tTitle"></h3><p id="tTag" class="muted"></p><video id="vid" controls playsinline crossorigin="anonymous"></video><div id="shelf" class="shelf"></div></div>

<div id="myListCard" class="card">
  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
    <b>My List (Saved for Next Time)</b>
    <span id="myListCount" class="muted">0 saved</span>
  </div>
  <input id="viewerProfile" placeholder="Your name or profile (saved for next time)" style="margin-top:8px">
  <button type="button" onclick="saveViewerProfile()">Remember My Profile</button>
  <button type="button" onclick="toggleMyList()">Save / Remove Current Movie in My List</button>
  <div id="myListShelf" class="shelf"></div>
</div>

  <div id="intl" class="card"><h3 id="uiIntlTitle">International Phone &amp; Video Room</h3><p id="uiIntlDesc" class="muted">Browser video rooms run over internet/data worldwide; carrier phone/SMS lines depend on local carrier coverage and country regulations.</p><input id="iRegion" value="Global • All Countries" placeholder="Country / Region"><input id="iRoom" value="CoopVideo-834973" placeholder="Room / Line"><button onclick="saveIntl()">Update Global Room</button><div id="iOut" class="muted">Room: CoopVideo-834973 • Global • All Countries</div></div>
  <div id="earn" class="card"><h3 id="uiEarnTitle">Support, Splits &amp; Offers</h3><input id="lLabel" placeholder="Offer or split label"><input id="lGross" type="number" step="0.01" placeholder="Gross amount"><input id="lSplit" type="number" step="0.1" value="20" placeholder="Partner split %"><label class="muted"><input id="lSettled" type="checkbox" style="width:auto"> Cleared &amp; settled funds</label><button onclick="addLedger()">Save Ledger Entry</button><div id="lSum" style="font-weight:700;color:#ff9c73;margin:6px 0">Settled Net Total: $0.00</div><div id="lRows" class="muted"></div></div>
</div>
<div id="chat" class="card"><h3 id="uiChatTitle">Live Global Room Chat</h3><div id="box" class="chat"></div><input id="who" value="Steven Cooper"><input id="msg" placeholder="Say hello from any country..."><button id="uiSend" onclick="send()">Send</button></div>
</div>
<script>
const T={{ titles|safe }};let cur=T[0],lang="en";
const L=[["en","English"],["es","Español"],["fr","Français"],["pt","Português"],["ar","العربية"],["ja","日本語"],["ko","한국어"],["hi","हिन्दी"]];
const TXT={en:["Coop Global Watch Lounge & Phone Hub","Language & Subtitles","International Phone & Video Room","Support, Splits & Offers","Live Global Room Chat","Send"],es:["Sala Global de Cine y Teléfono Coop","Idioma y Subtítulos","Teléfono y Sala Internacional","Repartos y Ofertas","Chat Global en Vivo","Enviar"],fr:["Salon Cinéma & Téléphone Coop","Langue & Sous-titres","Téléphone & Salon International","Partages & Offres","Chat Mondial en Direct","Envoyer"],pt:["Lounge Global de Filmes e Telefone Coop","Idioma e Legendas","Telefone e Sala Internacional","Divisões e Ofertas","Chat Global ao Vivo","Enviar"],ar:["صالة كوب العالمية للأفلام والهاتف","اللغة والترجمة","الهاتف والغرفة الدولية","النسب والعروض","الدردشة العالمية المباشرة","إرسال"],ja:["Coop グローバル映画＆通話ラウンジ","言語と字幕","国際通話＆ビデオルーム","分配＆オファー","グローバル・ライブチャット","送信"],ko:["Coop 글로벌 영화 & 통화 라운지","언어 및 자막","국제 통화 & 비데오 룸","수익 배분 & 제안","글로벌 라이브 채팅","보내기"],hi:["Coop ग्लोबल मूवी और कॉल लाउंज","भाषा और सबटाइटल","अंतर्राष्ट्रीय फ़ोन और वीडियो रूम","हिस्से और ऑफ़र","लाइव ग्लोबल चैट","भेजें"]};

const VIEWER_STORAGE_KEY = "coop_viewer_key";
const LANG_STORAGE_KEY = "coop_preferred_lang";
let myListIds = new Set();

function getViewerKey() {
  const saved = localStorage.getItem(VIEWER_STORAGE_KEY);
  const el = document.getElementById("viewerProfile");
  const whoEl = document.getElementById("who");
  const val = (el && el.value.trim()) || saved || (whoEl && whoEl.value.trim()) || "Steven Cooper";
  localStorage.setItem(VIEWER_STORAGE_KEY, val);
  if (el && el.value !== val) el.value = val;
  if (whoEl && !whoEl.value.trim()) whoEl.value = val;
  return val;
}

function saveViewerProfile() {
  const v = getViewerKey();
  localStorage.setItem(VIEWER_STORAGE_KEY, v);
  const whoEl = document.getElementById("who");
  if (whoEl) whoEl.value = v;
  loadMyList();
}

async function loadMyList() {
  const viewer = encodeURIComponent(getViewerKey());
  const r = await fetch("/api/watchlist?viewer=" + viewer);
  const d = await r.json();
  const items = d.items || [];
  myListIds = new Set(items.map(x => Number(x.title_id)));
  const cnt = document.getElementById("myListCount");
  if (cnt) cnt.textContent = items.length + " saved";
  const boxEl = document.getElementById("myListShelf");
  if (!boxEl) return;
  if (!items.length) {
    boxEl.innerHTML = "<div class='muted'>No saved movies yet. Pick any movie and save it for next time.</div>";
    return;
  }
  boxEl.innerHTML = items.map(it => {
    const idx = T.findIndex(m => Number(m.id) === Number(it.title_id));
    const clickAttr = idx >= 0 ? `onclick="pick(T[${idx}])"` : "";
    return `<div class="tile" ${clickAttr}><b>${esc(it.title)}</b><div class="muted">${esc(it.category || "Movie")} • ${esc(it.duration_label || "")}</div></div>`;
  }).join("");
}

async function toggleMyList() {
  if (!cur || cur.id === undefined) return;
  const viewer = getViewerKey();
  const idNum = Number(cur.id);
  const action = myListIds.has(idNum) ? "remove" : "save";
  await fetch("/api/watchlist", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      viewer_key: viewer,
      title_id: idNum,
      action: action,
      list_status: "saved",
      preferred_lang: lang
    })
  });
  await loadMyList();
}

window.addEventListener("DOMContentLoaded", () => {
  const savedLang = localStorage.getItem(LANG_STORAGE_KEY);
  if (savedLang && typeof setLang === "function") {
    setLang(savedLang);
  }
  const origSetLang = window.setLang;
  if (typeof origSetLang === "function") {
    window.setLang = function(c) {
      localStorage.setItem(LANG_STORAGE_KEY, c);
      return origSetLang(c);
    };
  }
  getViewerKey();
  loadMyList();
});

const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function setLang(c){lang=c;document.documentElement.dir=c==="ar"?"rtl":"ltr";const m=TXT[c]||TXT.en;[uiBrand.textContent,uiLangTitle.textContent,uiIntlTitle.textContent,uiEarnTitle.textContent,uiChatTitle.textContent,uiSend.textContent]=m;langBar.innerHTML=L.map(([k,n])=>`<button type="button" class="lb ${k===c?"on":""}" onclick="setLang('${k}')">${n}</button>`).join("");loadTracks();}
function loadTracks(){let tr=[];try{tr=JSON.parse(cur.subtitles_json||"[]");}catch(e){}if(!tr.length)tr=L.map(([k,n])=>({lang:k,label:n+" CC",src:""}));trackSel.innerHTML=tr.map((x,i)=>`<option value="${i}">${esc(x.label)} (WebVTT ready)</option>`).join("");const idx=Math.max(0,tr.findIndex(x=>x.lang===lang));trackSel.value=String(idx);applyTrack();}
function applyTrack(){let tr=[];try{tr=JSON.parse(cur.subtitles_json||"[]");}catch(e){}const x=tr[parseInt(trackSel.value||"0",10)||0];Array.from(vid.querySelectorAll("track")).forEach(e=>e.remove());if(x&&x.src){const el=document.createElement("track");el.kind="subtitles";el.srclang=x.lang||lang;el.label=x.label||"CC";el.src=x.src;el.default=true;vid.appendChild(el);}}
function saveIntl(){const r=(iRegion.value||"Global • All Countries").trim(),rm=(iRoom.value||"CoopVideo-834973").trim();tReg.textContent=r;iOut.textContent="Room: "+rm+" • "+r;}
function pick(t){cur=t;tTitle.textContent=t.title;tTag.textContent=t.tagline;tReg.textContent=t.regions_label||"Global • All Countries";vid.src=t.video_url;loadTracks();vid.play().catch(()=>{});load();}
function shelfEl(){shelf.innerHTML=T.map((t,i)=>`<div class="tile" onclick="pick(T[${i}])"><b>${esc(t.title)}</b><div class="muted">${esc(t.category)} • ${esc(t.duration_label)}</div><div class="muted">${esc(t.regions_label||"Global")}</div></div>`).join("");}
async function load(){const r=await fetch("/api/messages?room=title-"+cur.id);const rows=await r.json();box.innerHTML=rows.map(m=>`<div style="padding:5px 0;border-bottom:1px solid #1c222e"><b style="color:#ff9c73">${esc(m.author)}:</b> ${esc(m.body)}</div>`).join("")||"<div class='muted'>No messages yet.</div>";box.scrollTop=box.scrollHeight;}
async function send(){const b=msg.value.trim();if(!b)return;await fetch("/api/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({room_key:"title-"+cur.id,author:(who.value||"Guest").trim().slice(0,40),body:b.slice(0,500)})});msg.value="";load();}
async function loadLedger(){const r=await fetch("/api/ledger");const d=await r.json();lSum.textContent="Settled Net Total: $"+Number(d.settled_net_total||0).toFixed(2);lRows.innerHTML=(d.entries||[]).map(x=>`<div style="padding:4px 0;border-bottom:1px solid #1c222e"><b>${esc(x.label)}</b> — $${Number(x.gross_amount).toFixed(2)} (${x.split_pct}% split) • ${x.settled?"<b>Settled</b>":"Pending"}</div>`).join("")||"No ledger entries yet.";}
async function addLedger(){const label=lLabel.value.trim(),gross_amount=parseFloat(lGross.value),split_pct=parseFloat(lSplit.value||0),settled=lSettled.checked;if(!label||!(gross_amount>0))return;await fetch("/api/ledger",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({label,gross_amount,split_pct,settled})});lLabel.value="";lGross.value="";loadLedger();}
setLang("en");pick(T[0]);shelfEl();loadLedger();setInterval(load,3000);
</script></body></html>"""

@app.route("/")
def index():
    with db_conn() as db:
        rows=[dict(r) for r in db.execute("SELECT * FROM watch_lounge_catalog ORDER BY id ASC").fetchall()]
    return render_template_string(HTML, titles=json.dumps(rows))

@app.route("/api/messages")
def get_m():
    room=request.args.get("room","title-1")
    with db_conn() as db:
        rows=[dict(r) for r in db.execute("SELECT * FROM messages WHERE room_key=? ORDER BY id ASC LIMIT 100",(room,)).fetchall()]
    return jsonify(rows)

@app.route("/api/messages", methods=["POST"])
def post_m():
    d=request.get_json(force=True)
    b=(d.get("body") or d.get("message") or "").strip()[:500]
    if not b: return jsonify({"ok":False}),400
    rk=(d.get("room_key") or d.get("room") or "global-lounge").strip()[:80]
    who=(d.get("author") or d.get("sender") or "Steven Cooper").strip()[:40]
    with db_conn() as db:
        db.execute("INSERT INTO messages (room_key,author,body) VALUES (?,?,?)",(rk,who,b))
        has_cm = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='chat_messages'").fetchone()
        if has_cm:
            db.execute("INSERT INTO chat_messages (room,sender,body) VALUES (?,?,?)",(rk,who,b))
    return jsonify({"ok":True})

@app.route("/api/ledger", methods=["GET", "POST"])
def api_ledger():
    with db_conn() as db:
        if request.method == "POST":
            d = request.get_json(force=True)
            b = (d.get("label") or "").strip()[:120]
            g = float(d.get("gross_amount") or 0)
            s = float(d.get("split_pct") or 0)
            st = 1 if d.get("settled") else 0
            if not b or g <= 0: return jsonify({"ok": False}), 400
            db.execute("INSERT INTO ledger (label, gross_amount, split_pct, settled) VALUES (?,?,?,?)", (b, g, s, st))
            return jsonify({"ok": True})
        rows = [dict(r) for r in db.execute("SELECT * FROM ledger ORDER BY id DESC LIMIT 50").fetchall()]
        net = sum(r["gross_amount"] * (1.0 - r["split_pct"] / 100.0) for r in rows if r["settled"])
        return jsonify({"entries": rows, "settled_net_total": round(net, 2)})


@app.route("/subtitles/sample-en.vtt")
def sample_vtt():
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nCoop Watch Lounge captions active.\n\n00:00:05.500 --> 00:00:10.000\nSwitch rooms or titles anytime in the Live Chat screen.\n"
    return vtt, 200, {"Content-Type": "text/vtt; charset=utf-8"}

@app.route("/chat")
def live_chat_screen():
    html_page = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Coop Live Chat Screen</title>
  <style>
    body{font-family:system-ui,sans-serif;background:#0b1020;color:#f3f6ff;margin:0;padding:16px}
    .bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
    select,input,button{padding:10px;border-radius:8px;border:1px solid #2b385c;background:#141d38;color:#fff}
    button{background:#2563eb;border:none;font-weight:600;cursor:pointer}
    #feed{background:#111930;border:1px solid #233052;border-radius:10px;padding:12px;height:55vh;overflow:auto;margin-bottom:12px}
    .msg{padding:8px 0;border-bottom:1px solid #1d2947}
    .meta{font-size:12px;color:#9fb0d9}
    .row{display:flex;gap:8px}
    #msgInput{flex:1}
  </style>
</head>
<body>
  <h2>Live Chat Screen</h2>
  <div class="bar">
    <select id="roomSelect" onchange="loadMsgs()">
      <option value="global-lounge">global-lounge</option>
      <option value="CoopVideo-834973">CoopVideo-834973</option>
      <option value="studio-sessions">studio-sessions</option>
      <option value="title-1">title-1</option>
    </select>
    <input id="senderInput" value="Steven Cooper" size="16">
    <a href="/" style="color:#93c5fd;align-self:center;margin-left:auto">Back to Lounge</a>
  </div>
  <div id="feed"></div>
  <form class="row" onsubmit="sendMsg(event)">
    <input id="msgInput" placeholder="Type a live room message..." required>
    <button type="submit">Send</button>
  </form>
  <script>
    const roomEl = document.getElementById("roomSelect");
    const feedEl = document.getElementById("feed");
    async function loadMsgs(){
      const r = encodeURIComponent(roomEl.value);
      const res = await fetch("/api/messages?room=" + r);
      const data = await res.json();
      const list = Array.isArray(data) ? data : (data.messages || []);
      feedEl.innerHTML = list.map(m =>
        `<div class="msg"><div class="meta">${m.sender || m.author || "Guest"} • ${m.room || m.room_key || roomEl.value}</div><div>${m.body || m.message || ""}</div></div>`
      ).join("") || "<div class='meta'>No messages in this room yet.</div>";
      feedEl.scrollTop = feedEl.scrollHeight;
    }
    async function sendMsg(e){
      e.preventDefault();
      const inp = document.getElementById("msgInput");
      const sender = document.getElementById("senderInput").value.trim() || "Steven Cooper";
      const body = inp.value.trim();
      if(!body) return;
      await fetch("/api/messages", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({room: roomEl.value, room_key: roomEl.value, sender, author: sender, body, message: body})
      });
      inp.value = "";
      loadMsgs();
    }
    loadMsgs();
    setInterval(loadMsgs, 3000);
  </script>
</body>
</html>"""
    return html_page, 200, {"Content-Type": "text/html; charset=utf-8"}

@app.route("/api/titles")
def api_titles():
    import csv, sqlite3
    from flask import jsonify
    db_p = Path(__file__).resolve().parent / "lounge.db"
    if db_p.exists():
        try:
            c = sqlite3.connect(str(db_p))
            c.row_factory = sqlite3.Row
            rows = [dict(r) for r in c.execute("SELECT * FROM watch_lounge_catalog ORDER BY id ASC").fetchall()]
            return jsonify({"titles": rows, "count": len(rows)})
        except Exception:
            pass
    csv_p = Path(__file__).resolve().parent / "lounge_titles.csv"
    rows = []
    if csv_p.exists():
        with open(csv_p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    return jsonify({"titles": rows, "count": len(rows)})



from watchlist_routes import register_watchlist
register_watchlist(app)


@app.route("/api/catalog.json")
def api_catalog_json():
    import sqlite3
    from flask import jsonify, make_response, request
    status_f = (request.args.get("status") or "").strip().lower()
    rights_f = (request.args.get("rights") or "").strip().lower()
    q_f = (request.args.get("q") or "").strip().lower()

    db_p = Path(__file__).resolve().parent / "lounge.db"
    conn = sqlite3.connect(str(db_p))
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT * FROM watch_lounge_catalog ORDER BY id ASC").fetchall()]
    conn.close()

    if status_f:
        rows = [r for r in rows if (r.get("rotation_status") or "").lower() == status_f]
    if rights_f:
        rows = [r for r in rows if (r.get("rights_status") or "").lower() == rights_f]
    if q_f:
        rows = [
            r for r in rows
            if q_f in (r.get("title") or "").lower()
            or q_f in (r.get("category") or "").lower()
            or q_f in (r.get("tagline") or "").lower()
        ]

    resp = make_response(jsonify({
        "scope": "nationwide_and_worldwide",
        "regions": "Global • All Countries",
        "count": len(rows),
        "titles": rows
    }))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=8772)
