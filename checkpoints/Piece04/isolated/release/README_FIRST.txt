PIECE04 — MISSING-HANDOFF CORRECTION CHECKPOINT

This is a reconstructed, isolated recovery package based on the Library copy of
Coop_Native_Handoff_Concurrency_SourceGated_Release_2026-11-22.zip.

FIRST: read PACKAGE_STATUS.md and LEDGER_2026-12-08.txt.

The correction allows coop_browser_handoff.py to be absent only when the path
is truly absent. Symlinks/non-regular files are rejected. If installation is
ever explicitly authorized and later rolled back, the utility removes the newly
created handoff only when its current SHA-256 exactly matches the installed hash
recorded in the rollback manifest. The worker is restored from the backup.

Do not run --install now. On-device preflight is still required and all exact
source/schema gates remain mandatory. This package has not been installed or
live verified. It does not change databases, keys, tasks, approvals, scheduler,
dispatcher, Brain, or background processes.

Run isolated tests only in a disposable extracted directory:
  python -m unittest discover -s tests -v

Read-only preflight, if/when owner authorizes proceeding:
  python install_coop_native_handoff.py --preflight

Installation is a separate action and is not authorized by this checkpoint.
