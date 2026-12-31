#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

COOP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB_PATH="${COOP_DB_PATH:-$COOP_DIR/coop.sqlite3}"

echo "Installing Coop runtime dependencies in Termux..."
if command -v pkg >/dev/null 2>&1; then
  pkg update -y
  pkg install -y python sqlite
else
  echo "Warning: 'pkg' not found; assuming python3 and sqlite3 are already installed."
fi

if [ ! -f "$COOP_DIR/.env" ] && [ -f "$COOP_DIR/.env.example" ]; then
  cp "$COOP_DIR/.env.example" "$COOP_DIR/.env"
  echo "Created $COOP_DIR/.env from .env.example"
fi

echo "Initializing SQLite schema at $DB_PATH..."
PYTHONPATH="$COOP_DIR" python3 "$COOP_DIR/COOP_MASTER.py" --db "$DB_PATH" init
PYTHONPATH="$COOP_DIR" python3 "$COOP_DIR/COOP_MASTER.py" --db "$DB_PATH" healthcheck

echo "Running end-to-end flow tests..."
PYTHONPATH="$COOP_DIR" python3 "$COOP_DIR/test_coop_flow.py"

echo "Coop setup complete."
