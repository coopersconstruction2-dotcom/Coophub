# COOP NATIVE HANDOFF CONCURRENCY — MISSING-HANDOFF CORRECTION
Date: 2026-12-08 (reconstructed from Library source package)

## Scope
This is a source/schema-gated candidate package for the existing native approval and Android URL handoff seam. It changes only `coop_worker.py` and `coop_browser_handoff.py` if an owner later runs its installer after every on-device gate passes. It creates no queue, database, approval store, dispatcher, scheduler, or Brain workflow.

## Missing-file correction
- `coop_browser_handoff.py` may be genuinely absent at preflight; this is recorded as an originally absent file in the rollback ZIP manifest.
- A symlink or non-regular object at that path is rejected. Existing files must still match one of the two exact approved baseline hashes.
- The rollback archive stores the original worker and records the handoff as absent rather than fabricating an original file.
- Rollback restores the worker and removes the newly created handoff only if it is a regular non-symlink file whose bytes still match the exact recorded post-install hash.
- A modified or symlinked new handoff blocks rollback before any target is changed.
- Existing source hashes, candidate hashes, and read-only DB schema gates are unchanged.

## Fresh isolated verification
- Full isolated suite: 24/24 PASS (21 recovered regression/guard tests + 3 new absent-handoff rollback tests).
- Python compilation: PASS for installer, rollback utility, worker transform, handoff candidate, and all test modules.
- New tests cover: absent-file manifest and restoration to absence; refusal when newly created file was modified; refusal for a symlink target.
- No browser was opened and no external action was performed.

## Required on-device gates
- `coop.py`: `82c649130f413843309abdd827fbeb50b037d136e87e5bf4a8dd02d67532bc0a`
- `coop_worker.py`: exact unpatched source `458fa8c1f9c918ab872a2df6621467ffc39b0d7884495d33b79fcf5eab9cc607`
- `coop_work_driver.py`: `837b0c13aa1b20a04253939fa37cd37026256813d3aa6cc2d4819ec62c903c62`
- Existing handoff, if present, must match one of the two exact approved baseline hashes embedded in installer.
- Existing `coop.sqlite3` and `coop_worker.sqlite3` must already satisfy all required tables/columns. Checks are read-only. Any mismatch blocks.

## Status
- Recovered: original source-gated release ZIP from Library.
- Corrected: installer and rollback support a genuinely absent handoff file with hash-gated safe removal.
- Tested: 24/24 isolated tests; compilation passed.
- Packaged: this recovery checkpoint ZIP.
- Installed: NO.
- Live phone verification: NO.
- Live Coop files, databases, keys, tasks, approvals, scheduler, and processes changed: NO.

This remains a candidate for on-device preflight, not authorization to install. It does not establish full Coop completion or Android runtime behavior.
