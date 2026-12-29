#!/usr/bin/env python3
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

target = Path.home() / "coop" / "payment_flow.py"
src = target.read_text(encoding="utf-8")

dup_block = """    tx_clean = (tx_ref or '').strip()
    require_ext = os.getenv('REQUIRE_EXTERNAL_TX_ID', '1') == '1'
    bad_ref = re.compile(r'^(test|mock|fake|none|null|manual|unverified|demo)', re.I)
    if require_ext and (len(tx_clean) < 6 or bad_ref.search(tx_clean)):
        raise ValueError(f'Rejected unverified tx_ref={tx_ref!r}')
    tx_clean = (tx_ref or '').strip()
    require_ext = os.getenv('REQUIRE_EXTERNAL_TX_ID', '1') == '1'
    bad_ref = re.compile(r'^(test|mock|fake|none|null|manual|unverified|demo)', re.I)
    if require_ext and (len(tx_clean) < 6 or bad_ref.search(tx_clean)):
        raise ValueError(f'Rejected unverified tx_ref={tx_ref!r}')"""

clean_block = """    tx_clean = (tx_ref or '').strip()
    require_ext = os.getenv('REQUIRE_EXTERNAL_TX_ID', '1') == '1'
    bad_ref = re.compile(r'^(?:test|mock|fake|none|null|manual|unverified|demo)(?:[-_:\\s]|$)', re.I)
    if require_ext and (len(tx_clean) < 6 or bad_ref.match(tx_clean)):
        raise ValueError(f'Rejected unverified tx_ref={tx_ref!r}')"""

if dup_block not in src:
    print("ERROR: Expected duplicate tx_ref block not found in payment_flow.py", file=sys.stderr)
    sys.exit(1)

stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
backup_path = Path.home() / "coop" / "repair_backups" / f"payment_flow.py.{stamp}.bak"
shutil.copy2(target, backup_path)
target.write_text(src.replace(dup_block, clean_block, 1), encoding="utf-8")
print(f"Backed up to {backup_path}")
print(f"Patched {target} successfully.")
