#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
python3 migrate.py --status
python3 doctor.py
python3 -m unittest -v test_coop.py
