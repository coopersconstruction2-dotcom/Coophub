import datetime
import http.server
import json
import pathlib
import socketserver
import sqlite3
import sys

BASE_DIR = pathlib.Path.home() / "coop"
OUT_DIR = BASE_DIR / "out"
DB_PATH = BASE_DIR / "coop.sqlite3"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def stamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS coop_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE,
                record_type TEXT,
                label TEXT,
                coop_yes INTEGER DEFAULT 1,
                counterparty_yes INTEGER DEFAULT 0,
                outcome_status TEXT,
                settlement_status TEXT,
                preferred_rail TEXT,
                created_at TEXT,
                payload_json TEXT
            )
            """
        )
        conn.commit()


def sync_to_db(path: pathlib.Path, payload: dict):
    init_db()
    label = (
        payload.get("label")
        or payload.get("investor")
        or payload.get("brand")
        or payload.get("signed_in_user")
        or path.stem
    )
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO coop_records (
                filename, record_type, label, coop_yes, counterparty_yes,
                outcome_status, settlement_status, preferred_rail, created_at, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(filename) DO UPDATE SET
                record_type=excluded.record_type,
                label=excluded.label,
                coop_yes=excluded.coop_yes,
                counterparty_yes=excluded.counterparty_yes,
                outcome_status=excluded.outcome_status,
                settlement_status=excluded.settlement_status,
                preferred_rail=excluded.preferred_rail,
                payload_json=excluded.payload_json
            """,
            (
                path.name,
                str(payload.get("type", "coop_record")),
                str(label),
                1 if payload.get("coop_yes") is True else 0,
                1 if (payload.get("counterparty_yes") is True or payload.get("partner_yes") is True) else 0,
                str(payload.get("outcome_status", "open_awaiting_mutual_yes")),
                str(payload.get("settlement_status", "awaiting_verified_settlement")),
                str(payload.get("preferred_rail", "Cash App")),
                str(payload.get("created_at", now_iso())),
                json.dumps(payload, indent=2),
            ),
        )
        conn.commit()


def save_record(prefix: str, payload: dict) -> pathlib.Path:
    path = OUT_DIR / f"{prefix}_{stamp()}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    sync_to_db(path, payload)
    return path


def resolve_record_path(target: str) -> pathlib.Path:
    p = pathlib.Path(target)
    if p.exists():
        return p
    candidate = OUT_DIR / target
    if candidate.exists():
        return candidate
    if not target.endswith(".json"):
        candidate_json = OUT_DIR / f"{target}.json"
        if candidate_json.exists():
            return candidate_json
    matches = sorted(OUT_DIR.glob(f"*{target}*"))
    json_matches = [m for m in matches if m.suffix == ".json"]
    if json_matches:
        return json_matches[-1]
    raise FileNotFoundError(f"Could not find JSON record matching '{target}' in {OUT_DIR}")


def parse_lang_arg(args):
    lang = "en"
    cleaned = []
    i = 0
    while i < len(args):
        if args[i] == "--lang" and i + 1 < len(args):
            lang = args[i + 1]
            i += 2
        else:
            cleaned.append(args[i])
            i += 1
    return " ".join(cleaned).strip(), lang


def cmd_sign_in(user_name: str, role: str = "participant"):
    rec = {
        "type": "coop_session_signin",
        "signed_in_user": user_name,
        "role": role,
        "coop_yes": True,
        "counterparty_yes": False,
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "settlement_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_rule": "Marked settled only upon verified receipt",
        "created_at": now_iso(),
    }
    p = save_record("signin", rec)
    print(f"Saved sign-in log: {p}")


def cmd_pitch(investor: str, lang: str = "en"):
    rec = {
        "type": "coop_investor_pitch",
        "investor": investor,
        "locale": lang,
        "coop_yes": True,
        "counterparty_yes": False,
        "architecture_ref": {
            "local_db": str(DB_PATH),
            "outbound_dir": str(OUT_DIR),
            "cloud_targets": ["Cloudflare Workers", "Cloudflare R2"],
        },
        "commercial_model": {
            "flat_fee_audits_and_builds": "Standard flat-fee scope lock",
            "platform_royalty_target": "10% where agreed in writing",
            "travel_and_partner_share": "Requires explicit two-way yes & verified attribution",
        },
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "settlement_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_rule": "Marked settled only upon verified receipt",
        "created_at": now_iso(),
    }
    p = save_record("pitch", rec)
    print(f"Saved investor pitch log: {p}")


def cmd_commercial(brand: str, lang: str = "en"):
    rec = {
        "type": "coop_spec_commercial",
        "brand": brand,
        "locale": lang,
        "coop_yes": True,
        "counterparty_yes": False,
        "deliverables": [
            "Commercial script & scene breakdown",
            "Voiceover & 3D visual storyboard plan",
            "Sample commercial reel & licensing terms (subject to mutual yes)",
        ],
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "settlement_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_rule": "Marked settled only upon verified receipt",
        "created_at": now_iso(),
    }
    p = save_record("commercial", rec)
    print(f"Saved commercial spec log: {p}")


def cmd_endorse(brand: str, lang: str = "en"):
    rec = {
        "type": "coop_endorsement_draft",
        "brand": brand,
        "locale": lang,
        "coop_yes": True,
        "counterparty_yes": False,
        "agreement_status": "draft_awaiting_mutual_yes",
        "terms_summary": (
            "Active only when both Coop and an authorized brand representative "
            "explicitly agree (YES on both sides) to scope, compensation/percentage, "
            "and verification terms."
        ),
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "settlement_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_rule": "Marked settled only upon verified receipt",
        "created_at": now_iso(),
    }
    p = save_record("endorse", rec)
    print(f"Saved endorsement draft log: {p}")


def cmd_entry(category: str, label: str, pct: float = 0.0, rail: str = "Cash App"):
    cat = category.lower().strip()
    rec = {
        "type": f"coop_{cat}_agreement",
        "category": cat,
        "label": label,
        "coop_yes": True,
        "counterparty_yes": False,
        "your_percentage_pct": pct,
        "communication_logged": True,
        "outcome_status": "open_awaiting_mutual_yes",
        "loss_policy": "If a deal fails or takes a loss, record outcome honestly and keep moving forward",
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "preferred_rail": rail,
        "settlement_status": "awaiting_verified_settlement",
        "settled_at": None,
        "settlement_rule": "Marked settled only upon verified receipt",
        "created_at": now_iso(),
    }
    p = save_record(cat, rec)
    print(f"Saved {cat} agreement log: {p}")


def cmd_confirm_yes(target: str, note: str = ""):
    p = resolve_record_path(target)
    data = json.loads(p.read_text(encoding="utf-8"))
    data["coop_yes"] = True
    data["counterparty_yes"] = True
    data["counterparty_confirmed_at"] = now_iso()
    if note:
        data["counterparty_note"] = note
    if data.get("outcome_status") == "open_awaiting_mutual_yes":
        data["outcome_status"] = "active_both_yes"
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sync_to_db(p, data)
    print(f"Confirmed two-way YES on {p.name}")


def cmd_close_deal(target: str, status: str, note: str = ""):
    allowed = {"completed_pending_receipt", "no_deal", "closed_loss"}
    st = status.strip().lower()
    if st not in allowed:
        raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}")
    p = resolve_record_path(target)
    data = json.loads(p.read_text(encoding="utf-8"))
    data["outcome_status"] = st
    data["closed_at"] = now_iso()
    if note:
        data["outcome_note"] = note
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sync_to_db(p, data)
    print(f"Updated {p.name} -> outcome_status={st}")


def cmd_verify_receipt(target: str, rail: str, receipt_ref: str):
    allowed_rails = {"Cash App", "PayPal", "eCheck"}
    chosen_rail = rail.strip()
    if chosen_rail not in allowed_rails:
        raise ValueError("Rail must be Cash App, PayPal, or eCheck")
    p = resolve_record_path(target)
    data = json.loads(p.read_text(encoding="utf-8"))
    data["preferred_rail"] = chosen_rail
    data["settlement_status"] = "settled_verified_receipt"
    data["settled_at"] = now_iso()
    data["verified_receipt_ref"] = receipt_ref
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sync_to_db(p, data)
    print(f"Verified receipt on {p.name} via {chosen_rail} ({receipt_ref})")


def cmd_status():
    init_db()
    files = sorted(OUT_DIR.glob("*.json"))
    both_yes_count = 0
    pending_settlement = 0
    settled_count = 0
    for f in files:
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(j, dict):
                if j.get("coop_yes") is True and (j.get("counterparty_yes") is True or j.get("partner_yes") is True):
                    both_yes_count += 1
                st = j.get("settlement_status")
                if st == "awaiting_verified_settlement":
                    pending_settlement += 1
                elif st == "settled_verified_receipt":
                    settled_count += 1
        except Exception:
            pass
    print(f"Records dir: {OUT_DIR}")
    print(f"SQLite DB: {DB_PATH}")
    print(f"Total JSON files: {len(files)}")
    print(f"BOTH YES (ACTIVE): {both_yes_count}")
    print(f"Awaiting verified settlement: {pending_settlement}")
    print(f"Verified settled receipts: {settled_count}")

def build_portal():
    html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Project Coop Portal</title>
  <style>
    body { margin:0; font-family:system-ui,sans-serif; background:#030712; color:#f9fafb; padding:20px; }
    .wrap { max-width:1100px; margin:0 auto; }
    .top { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px; }
    .badge { padding:5px 12px; border-radius:999px; background:rgba(6,182,212,0.15); border:1px solid #06b6d4; color:#67e8f9; font-size:0.85rem; }
    .panel { background:#111827; border:1px solid #1f2937; border-radius:10px; padding:12px; margin-bottom:14px; display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
    .inp { background:#030712; color:#f9fafb; border:1px solid #1f2937; padding:8px 10px; border-radius:8px; }
    .btn { background:#111827; color:#f9fafb; border:1px solid #1f2937; padding:8px 12px; border-radius:8px; cursor:pointer; }
    .btn.pri { background:rgba(6,182,212,0.18); border-color:#06b6d4; color:#cffafe; font-weight:600; }
    .tabs { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:14px; }
    .tab { background:#111827; color:#9ca3af; border:1px solid #1f2937; padding:8px 12px; border-radius:8px; cursor:pointer; }
    .tab.active { color:#f9fafb; border-color:#06b6d4; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:12px; }
    .card { background:#111827; border:1px solid #1f2937; border-radius:10px; padding:14px; cursor:pointer; transition:transform 0.2s,border-color 0.2s; }
    .card:hover { transform:translateY(-2px); border-color:#06b6d4; }
    .meta { color:#9ca3af; font-size:0.85rem; margin-top:4px; }
    .pill { display:inline-block; margin-top:8px; margin-right:6px; padding:3px 8px; border-radius:6px; font-size:0.75rem; background:#1f2937; }
    .pill.yes { background:rgba(6,182,212,0.2); border:1px solid #06b6d4; color:#67e8f9; }
    .modal-bg { position:fixed; inset:0; background:rgba(0,0,0,0.75); display:none; align-items:center; justify-content:center; padding:16px; }
    .modal-bg.open { display:flex; }
    .modal { background:#111827; border:1px solid #06b6d4; border-radius:12px; max-width:660px; width:100%; max-height:80vh; overflow:auto; padding:18px; }
    pre { background:#030712; padding:12px; border-radius:8px; overflow:auto; font-size:0.8rem; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h2 style="margin:0;">Project Coop Portal</h2>
        <div class="meta">Sign-In Required to Unlock Record Details - Two-Way YES & Verified Receipt Gated</div>
      </div>
      <span class="badge" id="badge">Signed Out</span>
    </div>
    <div class="panel">
      <input id="uName" class="inp" type="text" placeholder="Your name..." />
      <select id="uRole" class="inp">
        <option value="Owner / Operator">Owner / Operator</option>
        <option value="Partner / Host">Partner / Host</option>
        <option value="Investor / Brand">Investor / Brand</option>
      </select>
      <button class="btn pri" onclick="doSignIn()">Sign In</button>
      <button class="btn" onclick="doSignOut()">Sign Out</button>
      <span id="sMsg" class="meta"></span>
    </div>
    <div class="panel">
      <input id="qBox" class="inp" type="search" placeholder="Search records..." />
      <button class="btn" onclick="pickRail('Cash App')">Cash App</button>
      <button class="btn" onclick="pickRail('PayPal')">PayPal</button>
      <button class="btn" onclick="pickRail('eCheck')">eCheck</button>
      <span id="rMsg" class="meta"></span>
    </div>
    <div class="tabs" id="tabs">
      <button class="tab active" data-tab="all">All</button>
      <button class="tab" data-tab="travel">Travel</button>
      <button class="tab" data-tab="agreements">Deals</button>
      <button class="tab" data-tab="commercials">Pitches & Specs</button>
      <button class="tab" data-tab="ops">Logs & Briefs</button>
    </div>
    <div class="grid" id="grid"></div>
  </div>
  <div class="modal-bg" id="mBg" onclick="closeM()">
    <div class="modal" onclick="event.stopPropagation()">
      <button class="btn" style="float:right;" onclick="closeM()">Close</button>
      <h3 id="mTitle" style="margin-top:0;"></h3>
      <div id="mNote" class="meta" style="margin-bottom:10px;color:#67e8f9;"></div>
      <div style="margin-bottom:10px;display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn pri" onclick="flagAct('counterparty_yes_clicked')">Click to Confirm Two-Way YES</button>
        <button class="btn" onclick="flagAct('receipt_review_clicked')">Click to Flag Verified Receipt Check</button>
      </div>
      <pre id="mBody"></pre>
    </div>
  </div>
  <script>
    const KNOWN = ["travel_desk.json","brief_1.json","brief_2.json","brief_3.json","brief_4.json","brief_5.json","brief_6.json"];
    let rows = [], tab = "all", q = "", signer = null, curIdx = null;
    function refreshUI() {
      document.getElementById("badge").textContent = signer ? ("Signed In: " + signer.name) : "Signed Out";
      document.getElementById("sMsg").textContent = signer ? ("Session: " + signer.name + " (" + signer.role + ")") : "Sign in first to unlock card details.";
      draw();
    }
    function doSignIn() {
      const n = (document.getElementById("uName").value || "").trim();
      if (!n) { document.getElementById("sMsg").textContent = "Enter a name first."; return; }
      signer = { name: n, role: document.getElementById("uRole").value };
      refreshUI();
    }
    function doSignOut() { signer = null; refreshUI(); }
    function pickRail(r) {
      navigator.clipboard?.writeText(r).catch(() => {});
      document.getElementById("rMsg").textContent = "Rail: " + r + " (settled only upon verified receipt)";
    }
    function openCard(i) {
      const it = rows[i]; if (!it) return;
      if (!signer) { document.getElementById("sMsg").textContent = "Sign in first to inspect this record."; return; }
      curIdx = i;
      document.getElementById("mTitle").textContent = it.title;
      document.getElementById("mNote").textContent = "Signed in: " + signer.name + " | Two-Way YES: " + (it.bothYes ? "ACTIVE" : "PENDING") + " | Settlement: Verified receipt only";
      document.getElementById("mBody").textContent = JSON.stringify(it.raw, null, 2);
      document.getElementById("mBg").classList.add("open");
    }
    function flagAct(act) {
      if (!signer || curIdx === null) return;
      const it = rows[curIdx];
      document.getElementById("mNote").textContent = "Action '" + act + "' flagged by " + signer.name + " at " + new Date().toISOString() + ". Persist with CLI confirm-yes or verify-receipt.";
      if (it && typeof it.raw === "object") {
        it.raw.last_portal_click = { action: act, actor: signer.name, clicked_at: new Date().toISOString() };
        document.getElementById("mBody").textContent = JSON.stringify(it.raw, null, 2);
      }
    }
    function closeM() { document.getElementById("mBg").classList.remove("open"); }
    async function loadAll() {
      const names = new Set(KNOWN);
      try {
        const txt = await (await fetch("./")).text();
        [...txt.matchAll(/href="([^"]+\\.json)"/g)].forEach(m => names.add(m[1].split("/").pop()));
      } catch (e) {}
      const out = [];
      for (const fn of [...names].sort().reverse()) {
        try {
          const res = await fetch("./" + fn + "?t=" + Date.now());
          if (!res.ok) continue;
          const j = await res.json();
          let cat = "ops";
          if (/^(airport)_/.test(fn)) cat = "travel";
          else if (/^(garage|deal)_/.test(fn)) cat = "agreements";
          else if (/^(pitch|commercial|endorse)_/.test(fn)) cat = "commercials";
          const lbl = j.label || j.investor || j.brand || j.signed_in_user || fn;
          out.push({
            cat,
            title: lbl + " (" + fn + ")",
            sub: (j.type || "Coop Record") + " - Rail: " + (j.preferred_rail || "Cash App"),
            bothYes: j.coop_yes === true && (j.counterparty_yes === true || j.partner_yes === true),
            raw: j
          });
        } catch (e) {}
      }
      rows = out; draw();
    }
    function draw() {
      const g = document.getElementById("grid");
      const ql = q.trim().toLowerCase();
      const list = rows.filter(x => (tab === "all" || x.cat === tab) && (!ql || (x.title + " " + x.sub + " " + JSON.stringify(x.raw)).toLowerCase().includes(ql)));
      if (!list.length) { g.innerHTML = '<div class="card"><b>No records yet</b><div class="meta">Run sign-in, pitch, commercial, endorse, or entry to create records.</div></div>'; return; }
      g.innerHTML = list.map(x => {
        const idx = rows.indexOf(x);
        return '<div class="card" onclick="openCard(' + idx + ')"><b>' + x.title + '</b><div class="meta">' + x.sub + '</div><span class="pill ' + (x.bothYes ? "yes" : "") + '">' + (x.bothYes ? "BOTH YES" : "PENDING") + '</span><span class="pill">' + (signer ? "Open" : "Sign In") + '</span></div>';
      }).join("");
    }
    document.getElementById("tabs").addEventListener("click", e => {
      const b = e.target.closest(".tab"); if (!b) return;
      document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
      b.classList.add("active"); tab = b.dataset.tab; draw();
    });
    document.getElementById("qBox").addEventListener("input", e => { q = e.target.value || ""; draw(); });
    loadAll();
  </script>
</body>
</html>"""
    out = OUT_DIR / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Rebuilt portal UI: {out}")


def serve_out(port: int):
    init_db()
    build_portal()
    handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(*args, directory=str(OUT_DIR), **kwargs)
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Serving ~/coop/out at http://127.0.0.1:{port}/index.html")
        httpd.serve_forever()


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 ~/coop/scripts/coop_suite.py <init-db|sign-in|entry|pitch|commercial|endorse|confirm-yes|close-deal|verify-receipt|status|portal|serve> ...")
        sys.exit(1)
    cmd = sys.argv[1].lower()
    if cmd == "init-db":
        init_db()
        print(f"Initialized SQLite DB at {DB_PATH}")
    elif cmd == "portal":
        build_portal()
    elif cmd == "serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
        serve_out(port)
    elif cmd == "status":
        cmd_status()
    elif cmd == "sign-in" and len(sys.argv) >= 3:
        cmd_sign_in(" ".join(sys.argv[2:]))
    elif cmd == "entry" and len(sys.argv) >= 4:
        category = sys.argv[2]
        pct = float(sys.argv[-1]) if len(sys.argv) >= 5 else 0.0
        label = " ".join(sys.argv[3:-1]) if len(sys.argv) >= 5 else " ".join(sys.argv[3:])
        cmd_entry(category, label, pct)
    elif cmd in ("pitch", "commercial", "endorse") and len(sys.argv) >= 3:
        target, lang = parse_lang_arg(sys.argv[2:])
        {"pitch": cmd_pitch, "commercial": cmd_commercial, "endorse": cmd_endorse}[cmd](target, lang)
    elif cmd == "confirm-yes" and len(sys.argv) >= 3:
        target = sys.argv[2]
        note = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else ""
        cmd_confirm_yes(target, note)
    elif cmd == "close-deal" and len(sys.argv) >= 4:
        target = sys.argv[2]
        status = sys.argv[3]
        note = " ".join(sys.argv[4:]) if len(sys.argv) > 4 else ""
        cmd_close_deal(target, status, note)
    elif cmd == "verify-receipt" and len(sys.argv) >= 5:
        target = sys.argv[2]
        rail = sys.argv[3]
        receipt_ref = " ".join(sys.argv[4:])
        cmd_verify_receipt(target, rail, receipt_ref)
    else:
        print("Invalid arguments.")
        sys.exit(1)


if __name__ == "__main__":
    main()
