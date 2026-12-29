from pathlib import Path
from typing import Callable

from launch_verify import AppSpec
from live_runtime_template import build_app_spec, build_live_controller
import termux_controller as tc


def create_live_target_setup(
    allowed_packages: set[str],
    known_installed: set[str],
    package_name: str,
    spec_name: str = "Live Target App",
    ready_markers: tuple[str, ...] = ("Dashboard",),
    timeout_sec: float = 5.0,
    poll_interval_sec: float = 0.25,
    markers_file: str | Path = "screen_markers.json",
    launcher: Callable[[str], object] | None = None,
) -> tuple[tc.LiveTermuxController, AppSpec]:
    """Creates a live controller and AppSpec for a real Termux workflow."""
    ctrl = build_live_controller(
        allowed_packages=allowed_packages,
        known_installed=known_installed,
        markers_file=markers_file,
        launcher=launcher,
    )
    spec = build_app_spec(
        name=spec_name,
        package_name=package_name,
        ready_markers=ready_markers,
        timeout_sec=timeout_sec,
        poll_interval_sec=poll_interval_sec,
    )
    return ctrl, spec
