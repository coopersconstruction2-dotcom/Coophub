import os
import subprocess
from urllib.parse import urlparse


GATED_KEYWORDS = (
    "login", "sign in", "password", "2fa", "verification", "captcha",
    "checkout", "payment", "payout", "bank", "ssn", "submit application"
)


def preflight_check() -> tuple[bool, str]:
    if os.environ.get("COOP_AUTO_MODE", "guarded") not in ("guarded", "full_auto"):
        return False, "Invalid COOP_AUTO_MODE"
    if not os.path.exists(os.path.expanduser("~/coop/data")):
        return False, "Data directory missing"
    return True, "OK"


def requires_approval(risk_tier: str, screen_text: str = "") -> tuple[bool, str]:
    mode = os.environ.get("COOP_AUTO_MODE", "guarded")
    lowered = screen_text.lower()
    for kw in GATED_KEYWORDS:
        if kw in lowered:
            return True, f"Detected gated screen/action keyword: '{kw}'"
    if risk_tier == "gated":
        return True, "Task marked as gated risk tier"
    if mode == "guarded" and risk_tier == "cautious":
        return True, "Guarded mode requires approval for cautious actions"
    return False, ""


def open_url_in_chrome(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Blocked non-HTTP(S) URL: {url}"
    try:
        subprocess.run(
            ["am", "start", "-a", "android.intent.action.VIEW", "-d", url, "com.android.chrome"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=20,
        )
        return True, f"Opened {url} in Chrome"
    except FileNotFoundError:
        return True, f"Simulated open for {url} (no Android intent binary in current shell)"
    except subprocess.CalledProcessError as exc:
        return False, f"Failed opening URL: {exc.stderr.strip()}"


def trigger_tasker_task(task_name: str, param: str = "") -> tuple[bool, str]:
    cmd = ["am", "broadcast", "-a", "net.dinglisch.android.tasker.ACTION_TASK", "--es", "task_name", task_name]
    if param:
        cmd.extend(["--es", "param1", param])
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=20)
        return True, f"Triggered Tasker task '{task_name}'"
    except Exception as exc:
        return False, f"Tasker trigger failed: {exc}"
