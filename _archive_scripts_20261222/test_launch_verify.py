from launch_verify import AppSpec, LaunchStatus, launch_and_verify


class FakeController:
    def __init__(self, installed: set[str], screens: list[set[str]]) -> None:
        self.installed = installed
        self.screens = screens
        self.launched: list[str] = []
        self._step = 0

    def is_installed(self, package_name: str) -> bool:
        return package_name in self.installed

    def launch_app(self, package_name: str) -> None:
        self.launched.append(package_name)

    def visible_texts(self) -> set[str]:
        if not self.screens:
            return set()
        idx = min(self._step, len(self.screens) - 1)
        self._step += 1
        return self.screens[idx]


allowed = {"com.example.targetapp"}
spec = AppSpec(
    name="Target App",
    package_name="com.example.targetapp",
    ready_markers=("Dashboard", "Home"),
    timeout_sec=1.0,
    poll_interval_sec=0.1,
)

# 1. Ready flow
ready_res = launch_and_verify(
    FakeController(allowed, [{"Loading..."}, {"Dashboard"}]),
    spec,
    allowed,
)
assert ready_res.status == LaunchStatus.READY

# 2. Interrupted flow
intr_res = launch_and_verify(
    FakeController(allowed, [{"Sign in"}]),
    spec,
    allowed,
)
assert intr_res.status == LaunchStatus.INTERRUPTED and intr_res.matched_marker == "Sign in"

# 3. Rejected flow
rej_res = launch_and_verify(
    FakeController({"com.other.app"}, [{"Home"}]),
    AppSpec(name="Other", package_name="com.other.app", ready_markers=("Home",)),
    allowed,
)
assert rej_res.status == LaunchStatus.REJECTED

print("All launch_verify checks passed.")
