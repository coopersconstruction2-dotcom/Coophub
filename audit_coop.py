from pathlib import Path

base = Path.home() / "coop"
out_html = base / "out" / "index.html"
outbox = base / "outbox"
outbox.mkdir(parents=True, exist_ok=True)

print("=== 1. WORKSPACE FILES IN ~/coop ===")
for item in sorted(base.iterdir()):
    if item.is_file():
        print(f"  {item.name} ({item.stat().st_size} bytes)")

print("\n=== 2. ROOM INVITE CHECK IN out/index.html ===")
if out_html.exists():
    html = out_html.read_text(encoding="utf-8", errors="replace")
    print(f"  index.html size: {len(html)} bytes")
    for slug in ["word-stage", "domain-explorer", "cash-showdown", "quick-match"]:
        present = slug in html
        print(f"  room '{slug}' present: {present} -> ?room={slug}#coop-game-split")
    for fn in ["getRoomInviteUrl", "copyRoomInvite", "selectArenaRoom", "setArenaView"]:
        print(f"  handler {fn}: {fn in html}")
else:
    print("  Missing out/index.html")

print("\n=== 3. OUTBOX CONTENTS ===")
files = sorted(outbox.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
if not files:
    print("  (outbox is currently empty)")
else:
    for f in files[:10]:
        print(f"  {f.name} ({f.stat().st_size} bytes)")
