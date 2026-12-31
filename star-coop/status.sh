#!/usr/bin/env bash
set -e
echo "=== Star Coop Status (Dallas, TX) ==="
git -C ~/coop rev-parse --short HEAD 2>/dev/null || echo "no-git"
git -C ~/coop status -s | grep -E 'rail_choice\.json|\.bak' || echo "guards: ok"
echo "--- Docs ---"
find ~/coop/star-coop -maxdepth 2 -type f | sort
echo "--- DB Guard Check ---"
ls -la ~/coop/*.sqlite3 2>/dev/null || echo "no sqlite3 in ~/coop"
