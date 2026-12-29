from pathlib import Path
from typing import Callable

from launch_verify import AppSpec
import termux_controller as tc


def build_live_controller(
    allowed_packages: set[str],
    known_installed: set[str],
    markers_file: str | Path = "screen_markers.json",
    launcher: Callable[[str], object] | None = None,
) -> tc.LiveTermuxController:
    """Builds a LiveTermuxController backed by screen_markers.json and a Termux launcher."""
    active_launcher = launcher
    if active_launcher is None and hasattr(tc, "make_termux_launcher"):
        active_launcher = tc.make_termux_launcher()
    if active_launcher is None:
        active_launcher = lambda pkg: None

    return tc.LiveTermuxController(
        allowed_packages=allowed_packages,
        known_installed=known_installed,
        text_provider=lambda: tc.load_markers_from_file(markers_file),
        launcher=active_launcher,
    )


def build_app_spec(
    name: str,
    package_name: str,
    ready_markers: tuple[str, ...] = ("Dashboard",),
    timeout_sec: float = 5.0,
    poll_interval_sec: float = 0.25,
) -> AppSpec:
    return AppSpec(
        name=name,
        package_name=package_name,
        ready_markers=ready_markers,
        timeout_sec=timeout_sec,
        poll_interval_sec=poll_interval_sec,
    )
