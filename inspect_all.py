from pathlib import Path

outbox = Path.home() / "coop" / "outbox"
out_html = Path.home() / "coop" / "out" / "index.html"

print("=== QA REPORTS ===")
qa_files = sorted(outbox.glob("*qa_report*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
if qa_files:
    print(f"Latest QA: {qa_files[0].name}")
    print(qa_files[0].read_text(encoding="utf-8", errors="replace"))
else:
    print("No QA report found.")

print("=== OFFER-001 BRIEF ===")
offer_file = outbox / "offer-001_offer.txt"
if offer_file.exists():
    print(offer_file.read_text(encoding="utf-8", errors="replace"))
else:
    print("offer-001_offer.txt not found.")

print("=== ROOM INVITE LINKS & HANDLERS ===")
if out_html.exists():
    html = out_html.read_text(encoding="utf-8", errors="replace")
    for slug in ["word-stage", "domain-explorer", "cash-showdown", "quick-match"]:
        print(f"  {slug}: present={slug in html} -> ?room={slug}#coop-game-split")
    for fn in ["getRoomInviteUrl", "copyRoomInvite", "selectArenaRoom", "setArenaView"]:
        print(f"  {fn}: present={fn in html}")
