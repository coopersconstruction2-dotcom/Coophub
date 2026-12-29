import json, os, re, sqlite3, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROFILE = "Independent software builder and automation developer in Central Time (Dallas/Arlington, TX) experienced with Python 3, SQLite, Bash, workflow automation, structured research, and clear technical documentation."

def call_gemini(prompt: str) -> str | None:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 650}}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cands = data.get("candidates") or []
        parts = ((cands[0].get("content") or {}).get("parts")) or []
        txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
        return txt or None
    except Exception:
        return None

def build_packet(row: sqlite3.Row) -> str:
    title, summary = str(row["title"]), str(row["assignment_summary"])
    prompt = f"Write a brief, direct job/gig application packet in Markdown: 1) Fit & Eligibility Check, 2) Short Pitch (2-3 sentences), 3) Answers for Fit, Shipped Automation/Workflow, and Schedule/Availability, 4) Pre-Submit Checklist. No invented credentials.\nRole: {title}\nDetails: {summary}\nProfile: {PROFILE}"
    ai = call_gemini(prompt)
    if ai:
        return ai
    return "\n".join([
        "### Fit & Eligibility Check",
        f"- **Listing:** {title}",
        f"- **Details:** {summary}",
        "- **Verify:** Confirm remote/timezone eligibility, employment or contract terms, and pay on the posting.",
        "",
        "### Short Pitch",
        f"I build practical Python, SQLite, and workflow automation tools alongside structured research and clear documentation. For {title}, I focus on turning requirements into dependable steps with clear status tracking and careful quality checks in Central Time.",
        "",
        "### Draft Answers",
        "**Why are you a strong fit?** Hands-on Python, SQLite, scripting, and data/workflow organization paired with careful documentation and verification.",
        "**Practical workflow built:** Built a local-first Python and SQLite task/opportunity workflow with queue tracking, error handling, structured outputs, and human review checkpoints.",
        "**Availability:** Based in Central Time (Dallas/Arlington, TX) with flexible availability for deliverables and check-ins.",
        "",
        "### Pre-Submit Checklist",
        "- Review the full listing, tailor specifics, and keep approved_by_user=0 until you submit manually.",
    ])

def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: prep_app_packet.py <opportunity_id>")
    opp_id = int(sys.argv[1])
    db_path = Path.home() / "coop_work_ledger.db"
    outbox = Path.home() / "coop" / "outbox"
    outbox.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with sqlite3.connect(str(db_path), timeout=5) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM opportunities WHERE id = ?", (opp_id,)).fetchone()
        if not row:
            raise SystemExit(f"Opportunity #{opp_id} not found.")
        packet = build_packet(row)
        conn.execute("UPDATE opportunities SET draft_output = ?, updated_at = ? WHERE id = ?", (packet, now_iso, opp_id))
        conn.commit()
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(row["title"]).lower()).strip("-") or f"opp-{opp_id}"
    out_file = outbox / f"packet-{opp_id}-{slug}_{stamp}.md"
    doc = f"# Application Packet #{row['id']}: {row['title']}\n\n- **Source:** {row['source']}\n- **Status:** {row['status']} (approved_by_user={row['approved_by_user']})\n- **Prepared (UTC):** {now_iso}\n\n{packet}\n"
    out_file.write_text(doc, encoding="utf-8")
    print("Saved:", out_file)

if __name__ == "__main__":
    main()
