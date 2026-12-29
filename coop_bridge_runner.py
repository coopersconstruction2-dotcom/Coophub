import argparse
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_QUEUE_PATH = Path.home() / "coop" / "state" / "coop_action_queue.json"
DEFAULT_LOG_PATH = Path.home() / "coop" / "coop_bridge_runner.log"


def log_line(msg: str, log_path: Path = DEFAULT_LOG_PATH) -> None:
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def launch_package(pkg: str) -> tuple[bool, str]:
    if not pkg:
        return False, "missing package name"

    am_bin = shutil.which("am")
    if am_bin:
        proc = subprocess.run(
            [
                am_bin,
                "start",
                "-a",
                "android.intent.action.MAIN",
                "-c",
                "android.intent.category.LAUNCHER",
                "--user",
                "0",
                pkg,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        combined = "\n".join(x.strip() for x in (proc.stdout, proc.stderr) if x and x.strip())
        if proc.returncode == 0 or "brought to the front" in combined.lower():
            return True, combined or f"launched {pkg} via am start"
        return False, f"am start failed (rc={proc.returncode}): {combined}"

    termux_open_bin = shutil.which("termux-open")
    if termux_open_bin:
        proc = subprocess.run(
            [termux_open_bin, pkg],
            capture_output=True,
            text=True,
            check=False,
        )
        combined = "\n".join(x.strip() for x in (proc.stdout, proc.stderr) if x and x.strip())
        if proc.returncode == 0:
            return True, combined or f"launched {pkg} via termux-open"
        return False, f"termux-open failed (rc={proc.returncode}): {combined}"

    return False, "no supported launcher ('am' or 'termux-open') found in PATH"


def execute_action(action_obj: dict) -> tuple[bool, str]:
    action_type = (action_obj.get("type") or action_obj.get("action") or "").strip()
    if action_type in {"open_app", "launch_app"}:
        pkg = (
            action_obj.get("package")
            or action_obj.get("package_name")
            or action_obj.get("value")
            or ""
        ).strip()
        return launch_package(pkg)

    if action_type == "open_url":
        url = (action_obj.get("url") or action_obj.get("value") or "").strip()
        if not url:
            return False, "missing url"
        opener = shutil.which("termux-open-url") or shutil.which("termux-open")
        if not opener:
            return False, "no url opener found in PATH"
        proc = subprocess.run([opener, url], capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            return True, f"opened url {url}"
        return False, f"url open failed (rc={proc.returncode}): {proc.stderr.strip()}"

    if action_type in {"noop", "task_note"}:
        return True, action_obj.get("note") or "completed task_note"
    if action_type == "run_packet":
        opp_id = action_obj.get("opp_id") or action_obj.get("opportunity_id")
        if opp_id is None:
            return False, "missing opp_id"
        cmd = ["python3", str(Path.home() / "coop/coop_packet_runner.py"), str(int(opp_id))]
        if bool(action_obj.get("live")):
            cmd.append("--live")
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            return True, f"ran packet opp_{int(opp_id)} (live={bool(action_obj.get('live'))})"
        err = (proc.stderr or proc.stdout or "").strip()
        return False, f"run_packet failed (rc={proc.returncode}): {err}"

    return False, f"unsupported action type: {action_type}"


def load_queue(queue_path: Path) -> list[dict]:
    if not queue_path.exists():
        return []
    raw = queue_path.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    data = json.loads(raw)
    return data if isinstance(data, list) else [data]


def save_queue_atomic(queue_path: Path, items: list[dict]) -> None:
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = queue_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(items, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_path, queue_path)


def run_once(queue_path: Path) -> dict:
    items = load_queue(queue_path)
    if not items:
        return {"processed": 0, "remaining": 0, "results": []}

    results = []
    remaining = []
    for item in items:
        ok, msg = execute_action(item)
        results.append({"item": item, "ok": ok, "message": msg})
        if ok:
            log_line(f"[OK] action={item.get('type') or item.get('action')} msg={msg}")
        else:
            log_line(f"[FAIL] action={item.get('type') or item.get('action')} msg={msg}")
            remaining.append(item)

    save_queue_atomic(queue_path, remaining)
    return {"processed": len(results), "remaining": len(remaining), "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Reliable Coop action queue runner using am start.")
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE_PATH), help="Path to queue JSON file")
    parser.add_argument("--once", action="store_true", help="Process current queue once and exit")
    parser.add_argument("--interval", type=float, default=2.0, help="Poll interval in seconds")
    parser.add_argument("--enqueue-pkg", help="Optional package to queue before running")
    args = parser.parse_args()

    qpath = Path(args.queue).expanduser()
    if args.enqueue_pkg:
        existing = load_queue(qpath)
        existing.append({"type": "open_app", "package": args.enqueue_pkg})
        save_queue_atomic(qpath, existing)

    if args.once:
        summary = run_once(qpath)
        print(json.dumps(summary, indent=2))
        return

    log_line(f"Starting bridge runner on queue={qpath} interval={args.interval}s")
    while True:
        try:
            run_once(qpath)
        except Exception as exc:
            log_line(f"[ERROR] loop exception: {exc}")
        time.sleep(max(0.5, args.interval))


if __name__ == "__main__":
    main()
