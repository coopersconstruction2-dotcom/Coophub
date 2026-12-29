import shutil
import subprocess


def make_universal_launcher(url_by_package: dict[str, str] | None = None):
    """Opens mapped URLs via termux-open-url, or launches Android packages via am / termux-open."""
    mapping = url_by_package or {}

    def _launch(package_name: str) -> dict[str, object]:
        target_url = mapping.get(package_name)
        if target_url and shutil.which("termux-open-url"):
            proc = subprocess.run(
                ["termux-open-url", target_url],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return {
                "method": "termux-open-url",
                "package": package_name,
                "target": target_url,
                "returncode": proc.returncode,
                "stdout": proc.stdout.strip(),
                "stderr": proc.stderr.strip(),
            }

        if shutil.which("am"):
            resolved = subprocess.run(
                [
                    "am",
                    "resolve-activity",
                    "--brief",
                    "-a",
                    "android.intent.action.MAIN",
                    "-c",
                    "android.intent.category.LAUNCHER",
                    package_name,
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            lines = [ln.strip() for ln in resolved.stdout.splitlines() if "/" in ln and not ln.startswith("No activity")]
            if lines:
                component = lines[-1]
                started = subprocess.run(
                    ["am", "start", "-n", component],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                return {
                    "method": "am-start-component",
                    "package": package_name,
                    "component": component,
                    "returncode": started.returncode,
                    "stdout": started.stdout.strip(),
                    "stderr": started.stderr.strip(),
                }

        if shutil.which("termux-open"):
            proc = subprocess.run(
                ["termux-open", package_name],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return {
                "method": "termux-open",
                "package": package_name,
                "returncode": proc.returncode,
                "stdout": proc.stdout.strip(),
                "stderr": proc.stderr.strip(),
            }

        raise RuntimeError(f"Unable to launch '{package_name}' via termux-open-url, am, or termux-open")

    return _launch
