from dataclasses import dataclass
from collections.abc import Callable
from enum import Enum
import subprocess
import time


class LaunchStatus(str, Enum):
    READY = "ready"
    INTERRUPTED = "interrupted"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class AppSpec:
    name: str
    package_name: str
    ready_markers: tuple[str, ...]
    interrupt_markers: tuple[str, ...] = ("Allow", "Update", "Sign in", "Verify")
    timeout_sec: float = 12.0
    poll_interval_sec: float = 0.5


@dataclass(frozen=True)
class LaunchResult:
    status: LaunchStatus
    package_name: str
    matched_marker: str | None = None
    elapsed_sec: float = 0.0
    detail: str = ""


def is_package_checkable_via_pm(package_name: str) -> bool | None:
    """Returns True if installed, False if explicitly not found, or None if pm/cmd is blocked."""
    try:
        res = subprocess.run(
            ["pm", "path", package_name],
            capture_output=True,
            text=True,
            timeout=3,
        )
        combined = f"{res.stdout}\n{res.stderr}"
        if "Failed transaction" in combined or "SecurityException" in combined:
            return None
        if res.returncode == 0 and "package:" in res.stdout:
            return True
        return False
    except Exception:
        return None


class LiveTermuxController:
    def __init__(
        self,
        allowed_packages: set[str] | None = None,
        known_installed: set[str] | None = None,
        text_provider: Callable[[], set[str]] | None = None,
        launcher: Callable[[str], None] | None = None,
    ) -> None:
        self.allowed_packages = allowed_packages or set()
        self.known_installed = known_installed or set()
        self.text_provider = text_provider
        self.launcher = launcher

    def is_installed(self, package_name: str) -> bool:
        checked = is_package_checkable_via_pm(package_name)
        if checked is not None:
            return checked
        return package_name in self.known_installed or package_name in self.allowed_packages

    def launch_app(self, package_name: str) -> None:
        if self.launcher is not None:
            self.launcher(package_name)
            return
        try:
            subprocess.run(
                [
                    "monkey",
                    "-p",
                    package_name,
                    "-c",
                    "android.intent.category.LAUNCHER",
                    "1",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )
        except OSError as exc:
            raise RuntimeError(f"Failed to execute launcher for {package_name}: {exc}") from exc

    def visible_texts(self) -> set[str]:
        if self.text_provider is None:
            return set()
        try:
            return set(self.text_provider())
        except Exception:
            return set()


import json
from pathlib import Path


def load_markers_from_file(path: str | Path = "screen_markers.json") -> set[str]:
    """Reads UI/state markers from a JSON file containing {"markers": [...]} or a list."""
    p = Path(path)
    if not p.exists():
        return set()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("markers"), list):
            return {str(item) for item in data["markers"]}
        if isinstance(data, list):
            return {str(item) for item in data}
    except Exception:
        return set()
    return set()


def make_termux_launcher(url_by_package: dict[str, str] | None = None):
    """Creates a launcher that uses termux-open-url when a mapped URL is configured."""
    mapping = url_by_package or {}

    def _launch(package_name: str) -> None:
        target_url = mapping.get(package_name)
        if target_url:
            subprocess.run(
                ["termux-open-url", target_url],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return
        raise RuntimeError(
            f"No Termux URL/intent configured for '{package_name}' (set url_by_package or custom launcher)"
        )

    return _launch


def route_launch_result(result: LaunchResult) -> dict[str, object]:
    """Maps a LaunchResult into a deterministic queue/dispatcher action."""
    if result.status == LaunchStatus.READY:
        action = "launched"
        retryable = False
    elif result.status == LaunchStatus.INTERRUPTED:
        action = "dead_letter_review"
        retryable = False
    elif result.status == LaunchStatus.REJECTED:
        action = "rejected"
        retryable = False
    else:
        action = "retry"
        retryable = True

    return {
        "action": action,
        "retryable": retryable,
        "status": result.status.value,
        "package_name": result.package_name,
        "matched_marker": result.matched_marker,
        "elapsed_sec": result.elapsed_sec,
        "detail": result.detail,
    }


def append_routed_event(
    routed: dict[str, object],
    log_path: str | Path = "launch_events.jsonl",
) -> Path:
    """Appends a routed launch result as a single JSON line."""
    target = Path(log_path)
    payload = {
        "logged_at_monotonic": round(time.monotonic(), 4),
        **routed,
    }
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload) + "\n")
    return target
