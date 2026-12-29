from dataclasses import dataclass
from enum import Enum
import time
from typing import Protocol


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


class DeviceController(Protocol):
    def is_installed(self, package_name: str) -> bool: ...
    def launch_app(self, package_name: str) -> None: ...
    def visible_texts(self) -> set[str]: ...


def launch_and_verify(
    controller: DeviceController,
    spec: AppSpec,
    allowed_packages: set[str],
) -> LaunchResult:
    start = time.monotonic()

    if spec.package_name not in allowed_packages:
        return LaunchResult(
            status=LaunchStatus.REJECTED,
            package_name=spec.package_name,
            detail="Package not in allowlist",
        )

    if not controller.is_installed(spec.package_name):
        return LaunchResult(
            status=LaunchStatus.TIMEOUT,
            package_name=spec.package_name,
            detail="Package not installed",
        )

    controller.launch_app(spec.package_name)
    deadline = start + spec.timeout_sec

    while time.monotonic() < deadline:
        texts = controller.visible_texts()

        for marker in spec.interrupt_markers:
            if marker in texts:
                return LaunchResult(
                    status=LaunchStatus.INTERRUPTED,
                    package_name=spec.package_name,
                    matched_marker=marker,
                    elapsed_sec=round(time.monotonic() - start, 2),
                    detail=f"Encountered blocking UI marker: {marker}",
                )

        for marker in spec.ready_markers:
            if marker in texts:
                return LaunchResult(
                    status=LaunchStatus.READY,
                    package_name=spec.package_name,
                    matched_marker=marker,
                    elapsed_sec=round(time.monotonic() - start, 2),
                    detail="Target screen verified",
                )

        time.sleep(spec.poll_interval_sec)

    return LaunchResult(
        status=LaunchStatus.TIMEOUT,
        package_name=spec.package_name,
        elapsed_sec=round(time.monotonic() - start, 2),
        detail="Timed out waiting for ready state",
    )
