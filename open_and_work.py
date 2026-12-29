import argparse
import json
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def run_cmd(args: list[str]) -> dict:
    if not shutil.which(args[0]):
        return {"ran": False, "cmd": args, "error": f"command not found: {args[0]}"}
    proc = subprocess.run(args, capture_output=True, text=True, check=False)
    return {
        "ran": True,
        "cmd": args,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def do_work(work_mode: str, url: str | None, note: str | None) -> dict:
    if work_mode == "http-check" and url:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "CoopWorker/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body_preview = resp.read(300).decode("utf-8", errors="replace")
                return {
                    "mode": "http-check",
                    "ok": True,
                    "http_status": resp.status,
                    "final_url": resp.geturl(),
                    "preview": body_preview,
                }
        except urllib.error.URLError as exc:
            return {
                "mode": "http-check",
                "ok": False,
                "error": str(exc),
            }

    return {
        "mode": "task-note",
        "ok": True,
        "note": note or "Coop launched target and completed active work step.",
    }


def open_and_work(
    package_name: str | None = None,
    url: str | None = None,
    wait_seconds: int = 3,
    work_mode: str = "task-note",
    note: str | None = None,
    out_file: str | None = None,
) -> dict:
    launch_info = None

    if url and shutil.which("termux-open-url"):
        launch_info = run_cmd(["termux-open-url", url])
    elif package_name:
        launcher = "am" if shutil.which("am") else ("termux-am" if shutil.which("termux-am") else None)
        if launcher:
            launch_info = run_cmd([
                launcher,
                "start",
                "-a",
                "android.intent.action.MAIN",
                "-c",
                "android.intent.category.LAUNCHER",
                package_name,
            ])
        else:
            launch_info = {"ran": False, "error": "neither 'am' nor 'termux-am' found in PATH"}

    time.sleep(max(0, wait_seconds))
    work_result = do_work(work_mode=work_mode, url=url, note=note)

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "package": package_name,
        "url": url,
        "waited_seconds": wait_seconds,
        "launch": launch_info,
        "work": work_result,
        "status": "completed" if work_result.get("ok") else "work_failed",
    }

    if out_file:
        out_path = Path(out_file).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        record["saved_to"] = str(out_path)

    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Open an app or URL and execute a Coop work step.")
    parser.add_argument("--package", help="Android package name (e.g. com.android.chrome)")
    parser.add_argument("--url", help="URL to open or inspect")
    parser.add_argument("--wait", type=int, default=3, help="Seconds to wait after launch")
    parser.add_argument("--work", choices=["task-note", "http-check"], default="task-note", help="Work step to run")
    parser.add_argument("--note", help="Custom note or task summary for task-note mode")
    parser.add_argument("--out", help="Optional path to save JSON result")
    args = parser.parse_args()

    result = open_and_work(
        package_name=args.package,
        url=args.url,
        wait_seconds=args.wait,
        work_mode=args.work,
        note=args.note,
        out_file=args.out,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
