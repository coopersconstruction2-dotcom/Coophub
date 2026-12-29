#!/usr/bin/env python3
"""On-demand discovery runner + prospect sync when bridge module is present."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
DISCOVERY = APP / "coop_gig_discovery.py"
BRIDGE = APP / "coop_discovery_prospect_bridge.py"
RESULTS = APP / "gig_discovery_results.json"


def main() -> int:
    if DISCOVERY.is_symlink() or not DISCOVERY.is_file():
        print("BLOCKED: discovery script missing or symlinked", file=sys.stderr)
        return 2
    if not BRIDGE.is_file():
        print(f"BLOCKED: required bridge script not present at {BRIDGE}", file=sys.stderr)
        return 2

    run = subprocess.run(
        [sys.executable, str(DISCOVERY), "--output-json", str(RESULTS)],
        cwd=str(APP),
        timeout=180,
        check=False,
    )
    if run.returncode:
        print(f"BLOCKED: discovery exited {run.returncode}; prospect sync not run", file=sys.stderr)
        return run.returncode

    sync = subprocess.run(
        [sys.executable, str(BRIDGE), "sync", "--apply", "--results", str(RESULTS)],
        cwd=str(APP),
        timeout=60,
        check=False,
    )
    if sync.returncode:
        print("BLOCKED: prospect bridge sync failed", file=sys.stderr)
        return sync.returncode

    print("PIPELINE=PASS; discovery candidates synced")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
