import json
import coop_app_launcher as cal
import live_runtime_template as lrt
from launch_verify import launch_and_verify

with open("/data/data/com.termux/files/home/coop/screen_markers.json", "w", encoding="utf-8") as f:
    json.dump({"markers": ["Example Domain"]}, f)

pkg = "com.android.chrome"
allowed = {pkg}
controller = lrt.build_live_controller(
    allowed_packages=allowed,
    known_installed=allowed,
    markers_file="/data/data/com.termux/files/home/coop/screen_markers.json",
    launcher=cal.make_universal_launcher({pkg: "https://example.com/"}),
)
spec = lrt.build_app_spec(
    name="Chrome Example",
    package_name=pkg,
    ready_markers=("Example Domain",),
    timeout_sec=3.0,
    poll_interval_sec=0.25,
)
result = launch_and_verify(controller, spec, allowed)
print(result)
