from pathlib import Path
import shutil

target = Path("/data/data/com.termux/files/home/coop/out/index.html")
if not target.exists():
    raise SystemExit(f"Missing target HTML: {target}")

backup = target.with_suffix(".html.pre_invites.bak")
if not backup.exists():
    shutil.copy2(target, backup)

# Strip prior coop-game-split / coop-arena-controls blocks if re-running cleanly
html = target.read_text(encoding="utf-8")
for start_marker, end_marker in [
    ('<style id="coop-unified-theme">', '</script>'),
    ('<section id="coop-game-split"', '</script>'),
]:
    if start_marker in html and end_marker in html:
        s_idx = html.find(start_marker)
        e_idx = html.find(end_marker, s_idx)
        if e_idx != -1:
            html = html[:s_idx] + html[e_idx + len(end_marker):]

invite_block = """
<style id="coop-unified-theme">
  :root {
    --coop-bg: #070b14;
    --coop-surface: #0d1424;
    --coop-card: #121c30;
    --coop-border: #24324d;
    --coop-text: #f8fafc;
    --coop-muted: #cbd5e1;
    --coop-play: #38bdf8;
    --coop-play-bg: rgba(56, 189, 248, 0.12);
    --coop-cash: #f59e0b;
    --coop-cash-soft: #fde68a;
    --coop-cash-bg: rgba(245, 158, 11, 0.14);
    --coop-radius: 14px;
    --coop-radius-sm: 10px;
    --coop-ease: cubic-bezier(0.22, 1, 0.36, 1);
  }

  @keyframes coopFadeUp {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
  }

  #coop-game-split {
    max-width: 1120px;
    margin: 24px auto;
    padding: 22px;
    border-radius: var(--coop-radius);
    background: var(--coop-surface);
    border: 1px solid var(--coop-border);
    color: var(--coop-text);
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.35);
    animation: coopFadeUp 260ms var(--coop-ease) both;
  }

  .coop-arena-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    margin-bottom: 18px;
  }

  .coop-arena-title { margin: 0; font-size: 1.35rem; color: var(--coop-text); }
  .coop-arena-sub { margin: 4px 0 0; color: var(--coop-muted); font-size: 0.92rem; }
  .coop-btn-group { display: flex; gap: 10px; flex-wrap: wrap; }

  .coop-btn {
    padding: 9px 14px;
    border-radius: var(--coop-radius-sm);
    border: 1px solid var(--coop-border);
    background: var(--coop-card);
    color: var(--coop-text);
    font-weight: 700;
    font-size: 0.88rem;
    cursor: pointer;
    transition: transform 170ms var(--coop-ease), border-color 170ms ease, box-shadow 170ms ease;
  }

  .coop-btn:hover {
    transform: translateY(-2px);
    border-color: var(--coop-play);
    box-shadow: 0 8px 18px rgba(0, 0, 0, 0.28);
  }

  .coop-btn:active { transform: translateY(0) scale(0.98); }
  .coop-btn-play { border-color: rgba(56, 189, 248, 0.55); background: var(--coop-play-bg); color: #7dd3fc; }
  .coop-btn-cash { border-color: rgba(245, 158, 11, 0.65); background: var(--coop-cash-bg); color: var(--coop-cash-soft); }

  #arena-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
    gap: 18px;
  }

  .coop-arena-panel {
    padding: 20px;
    border-radius: var(--coop-radius);
    background: var(--coop-card);
    border: 1px solid var(--coop-border);
    display: flex;
    flex-direction: column;
    gap: 12px;
    transition: transform 200ms var(--coop-ease), border-color 200ms ease, box-shadow 200ms ease;
    animation: coopFadeUp 280ms var(--coop-ease) both;
  }

  #play-game-arena { border-top: 3px solid var(--coop-play); }
  #cash-game-arena { border-top: 3px solid var(--coop-cash); box-shadow: 0 12px 28px rgba(245, 158, 11, 0.12); }

  .coop-badge-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
  .coop-badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 0.76rem; font-weight: 700; }
  .coop-badge-play { background: var(--coop-play-bg); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.45); }
  .coop-badge-cash { background: var(--coop-cash-bg); color: var(--coop-cash-soft); border: 1px solid rgba(245, 158, 11, 0.5); }
  .coop-badge-tag { background: rgba(16, 185, 129, 0.14); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.4); }

  .coop-panel-title { margin: 2px 0 0; font-size: 1.24rem; color: var(--coop-text); }
  .coop-panel-desc { margin: 0; color: var(--coop-muted); font-size: 0.92
python3 - << 'EOF'
from pathlib import Path

out_html = Path.home() / "coop" / "out" / "index.html"
outbox = Path.home() / "coop" / "outbox"

html = out_html.read_text(encoding="utf-8", errors="replace")
print("out/index.html bytes:", len(html))
for key in ["coopFadeUp", "coop-room-card", "copyRoomInvite", "applyInitialRoomInvite"]:
    print(f"  contains {key}: {key in html}")

if outbox.exists():
    recent = sorted(outbox.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)[:4]
    print("Recent outbox files:", [p.name for p in recent])
