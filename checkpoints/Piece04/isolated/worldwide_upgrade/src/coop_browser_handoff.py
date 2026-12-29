#!/usr/bin/env python3
"""Source-pinned browser handoff using Coop's EXISTING native worker approvals.

No separate browser-approval table or database is created. The exact
prospect/task/URL tuple is carried inside the existing worker approval payload,
verified against Stage30R's coop_work_bindings at approval and handoff, and
consumed once via the existing worker events ledger.

The native worker requires lead_id. This module requires the owner to supply it
explicitly; it NEVER treats lead_id as prospect_id or infers a relationship.
Browser handoff is Android URL opening only: no page interaction, answers,
clicks, form filling, submissions, messages, or payments.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

# Hashes captured from the phone-generated Coop_Work_Driver_Contract_Report.json.
# Runtime refuses to bind if any source has changed since that verified report.
EXPECTED_SOURCE_HASHES = {
    "coop.py": "82c649130f413843309abdd827fbeb50b037d136e87e5bf4a8dd02d67532bc0a",
    "coop_worker.py": "458fa8c1f9c918ab872a2df6621467ffc39b0d7884495d33b79fcf5eab9cc607",
    "coop_work_driver.py": "837b0c13aa1b20a04253939fa37cd37026256813d3aa6cc2d4819ec62c903c62",
}
BINDING_TABLE = "coop_work_bindings"
APPROVAL_ACTION = "other_external_action"
CONSUMED_EVENT = "browser_handoff_consumed"
ELIGIBLE_TASK_STATUSES = {"queued", "waiting_capability"}
PAYLOAD_SCHEMA = "coop.native-browser-handoff.v1"
HANDOFF_STATUS = "HANDOFF_REQUESTED_USER_REVIEW_REQUIRED"

def _now():
    return datetime.now(timezone.utc).isoformat()

class HandoffError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_runtime(app_root: Path | None = None):
    """Verify exact source identities BEFORE importing the existing modules."""
    root = (app_root or Path(__file__).resolve().parent).resolve()
    for filename, expected in EXPECTED_SOURCE_HASHES.items():
        path = root / filename
        if not path.is_file() or path.is_symlink():
            raise HandoffError(f"Required existing source missing/unsafe: {filename}")
        actual = _sha256(path)
        if actual != expected:
            raise HandoffError(f"Source identity mismatch for {filename}: {actual}")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        core = importlib.import_module("coop")
        worker = importlib.import_module("coop_worker")
        driver = importlib.import_module("coop_work_driver")
    except Exception as exc:
        raise HandoffError(f"Could not import source-pinned Coop modules: {exc}") from exc
    for module, filename in ((core, "coop.py"), (worker, "coop_worker.py"), (driver, "coop_work_driver.py")):
        module_path = Path(getattr(module, "__file__", "")).resolve()
        expected_path = (root / filename).resolve()
        if module_path != expected_path or _sha256(module_path) != EXPECTED_SOURCE_HASHES[filename]:
            raise HandoffError(f"Imported module identity mismatch for {filename}")
    # sqlite3.connect() creates a missing file. Refuse that behavior: only the
    # already-existing live databases may be opened by this integration.
    for module, expected_name in ((core, "coop.sqlite3"), (worker, "coop_worker.sqlite3")):
        db_value = getattr(module, "DB", None)
        if db_value is None:
            raise HandoffError(f"Existing database path is not exposed by {module.__name__}")
        db_path = Path(str(db_value)).expanduser()
        if db_path.name != expected_name or not db_path.is_file() or db_path.is_symlink():
            raise HandoffError(f"Refusing missing, symlinked, or unexpected database path: {db_path}")
    return core, worker, driver


def _validate_allowed_url(url: str, driver) -> str:
    if not isinstance(url, str) or not url or url != url.strip():
        raise HandoffError("URL missing or contains surrounding whitespace")
    if any(ord(c) < 32 or c.isspace() for c in url):
        raise HandoffError("URL contains whitespace/control characters")
    try:
        parsed = urlsplit(url)
        _ = parsed.port
    except ValueError as exc:
        raise HandoffError("Malformed URL") from exc
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise HandoffError("Only absolute HTTPS URLs are allowed")
    if parsed.username is not None or parsed.password is not None:
        raise HandoffError("Credential-bearing URLs are forbidden")
    # Delegate platform policy to the existing, source-hash-pinned Coop driver.
    try:
        accepted = driver.validate_url(url)
    except Exception as exc:
        raise HandoffError(f"URL rejected by Coop's approved-platform allowlist: {exc}") from exc
    if accepted != url:
        raise HandoffError("Coop URL validator did not preserve the exact URL")
    return url


def tuple_digest(prospect_id: int, task_id: int, exact_url: str) -> str:
    raw = json.dumps({"prospect_id": int(prospect_id), "task_id": int(task_id), "url": exact_url},
                     sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _row_value(row, key, index):
    try:
        return row[key]
    except (TypeError, IndexError, KeyError):
        return row[index]


def _current_binding(conn, prospect_id: int, task_id: int, exact_url: str, driver):
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {BINDING_TABLE, "prospects", "assigned_tasks"}.issubset(tables):
        raise HandoffError("Existing Coop prospect/task/Stage30R binding tables are missing")
    row = conn.execute(
        f"SELECT prospect_id,task_id,exact_url,tuple_sha256,revoked FROM {BINDING_TABLE} "
        "WHERE prospect_id=? AND task_id=? AND exact_url=?",
        (int(prospect_id), int(task_id), exact_url),
    ).fetchone()
    if row is None:
        raise HandoffError("Exact Stage30R prospect/task/URL ownership binding not found")
    p = int(_row_value(row, "prospect_id", 0)); t = int(_row_value(row, "task_id", 1))
    u = _row_value(row, "exact_url", 2); stored = _row_value(row, "tuple_sha256", 3)
    revoked = int(_row_value(row, "revoked", 4))
    if revoked != 0:
        raise HandoffError("Stage30R ownership binding is revoked")
    actual = tuple_digest(p, t, u)
    if actual != stored:
        raise HandoffError("Stage30R ownership tuple digest mismatch")
    prospect = conn.execute("SELECT source_url FROM prospects WHERE id=?", (p,)).fetchone()
    if prospect is None or prospect[0] != u:
        raise HandoffError("Current prospect source URL differs from the exact ownership binding")
    task = conn.execute("SELECT status FROM assigned_tasks WHERE id=?", (t,)).fetchone()
    if task is None or task[0] not in ELIGIBLE_TASK_STATUSES:
        raise HandoffError("Task is missing or no longer eligible for owner-reviewed handoff")
    _validate_allowed_url(u, driver)
    return actual


def list_bindings(*, core=None, driver=None):
    if core is None or driver is None:
        loaded = load_runtime()
        core = core or loaded[0]; driver = driver or loaded[2]
    conn = core.connect()
    try:
        rows = conn.execute(
            f"SELECT id,prospect_id,task_id,exact_url FROM {BINDING_TABLE} ORDER BY id"
        ).fetchall()
        result = []
        for r in rows:
            item = {"binding_id": int(_row_value(r,"id",0)),
                    "prospect_id": int(_row_value(r,"prospect_id",1)),
                    "task_id": int(_row_value(r,"task_id",2)),
                    "exact_url": _row_value(r,"exact_url",3)}
            try:
                _current_binding(conn, item["prospect_id"], item["task_id"], item["exact_url"], driver)
                item["eligibility"] = "eligible_for_native_owner_approval"
            except Exception as exc:
                item["eligibility"] = f"blocked: {exc}"
            result.append(item)
        return result
    finally:
        conn.close()


def _binding_by_id(conn, binding_id: int):
    row = conn.execute(
        f"SELECT prospect_id,task_id,exact_url FROM {BINDING_TABLE} WHERE id=?", (int(binding_id),)
    ).fetchone()
    if row is None:
        raise HandoffError("Stage30R binding ID not found")
    return int(_row_value(row,"prospect_id",0)), int(_row_value(row,"task_id",1)), _row_value(row,"exact_url",2)


def _approval_payload(prospect_id, task_id, exact_url, binding_sha):
    tuple_record = {
        "schema": PAYLOAD_SCHEMA,
        "prospect_id": int(prospect_id),
        "task_id": int(task_id),
        "approved_url": exact_url,
        "binding_sha256": binding_sha,
    }
    body = json.dumps(tuple_record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    subject = f"Coop browser handoff review: prospect #{prospect_id}, task #{task_id}"
    payload = {"destination": exact_url, "subject": subject, "body": body}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return subject, body, raw, hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _get_worker_approval(worker_conn, request_id: int):
    row = worker_conn.execute("SELECT * FROM approvals WHERE id=?", (int(request_id),)).fetchone()
    if row is None:
        raise HandoffError("Native Coop worker approval request not found")
    return row


def _verify_native_approval(row, request_id, confirm_hash, driver):
    if row["action"] != APPROVAL_ACTION:
        raise HandoffError("Native approval is not the expected Coop other_external_action request")
    if row["payload_sha256"] != confirm_hash:
        raise HandoffError("Native worker approval payload hash mismatch")
    try:
        payload = json.loads(row["payload_json"])
        body = json.loads(payload["body"])
    except Exception as exc:
        raise HandoffError("Native worker approval payload is malformed") from exc
    if payload.get("destination") != body.get("approved_url") or row["destination"] != body.get("approved_url"):
        raise HandoffError("Native approval destination differs from its exact approved URL")
    if body.get("schema") != PAYLOAD_SCHEMA:
        raise HandoffError("Native approval payload schema mismatch")
    expected = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(expected.encode("utf-8")).hexdigest()
    if digest != confirm_hash:
        raise HandoffError("Native worker approval payload digest is invalid")
    _validate_allowed_url(body["approved_url"], driver)
    return body


def request_for_binding(binding_id: int, lead_id: int, *, core=None, worker=None, driver=None):
    if core is None or worker is None or driver is None:
        loaded = load_runtime()
        core = core or loaded[0]; worker = worker or loaded[1]; driver = driver or loaded[2]
    if isinstance(lead_id, bool) or int(lead_id) <= 0:
        raise HandoffError("An explicit positive native worker lead_id is required")
    cc = core.connect()
    try:
        prospect_id, task_id, exact_url = _binding_by_id(cc, binding_id)
        binding_sha = _current_binding(cc, prospect_id, task_id, exact_url, driver)
    finally:
        cc.close()
    subject, body, raw, digest = _approval_payload(prospect_id, task_id, exact_url, binding_sha)
    # Serialize lookup + creation on ONE existing worker DB connection.
    # The connection-aware worker seam writes the approval and its event but
    # deliberately does not commit; this function owns the transaction.
    wc = worker.connect()
    try:
        wc.execute("BEGIN IMMEDIATE")
        prior = wc.execute(
            "SELECT id FROM approvals WHERE lead_id=? AND action=? AND destination=? AND payload_json=? AND payload_sha256=? AND status='pending'",
            (int(lead_id), APPROVAL_ACTION, exact_url, raw, digest),
        ).fetchall()
        if len(prior) > 1:
            raise HandoffError("Multiple identical native pending approvals exist; owner review required")
        if len(prior) == 1:
            request_id = int(prior[0][0])
            reused = True
        else:
            create_on_connection = getattr(worker, "create_approval_in_transaction", None)
            if not callable(create_on_connection):
                raise HandoffError("Worker lacks the transaction-aware native approval creation seam; refusing unsafe fallback")
            # Preserve the existing public create_approval(a) API for all other
            # callers. This internal seam receives the already-locked connection.
            request_id = create_on_connection(
                wc, SimpleNamespace(lead_id=int(lead_id), action=APPROVAL_ACTION,
                                    destination=exact_url, subject=subject, body=body)
            )
            rows = wc.execute(
                "SELECT id FROM approvals WHERE id=? AND lead_id=? AND action=? AND destination=? AND payload_json=? AND payload_sha256=? AND status='pending'",
                (int(request_id), int(lead_id), APPROVAL_ACTION, exact_url, raw, digest),
            ).fetchall()
            if len(rows) != 1:
                raise HandoffError("Transaction-aware worker did not create exactly one matching pending approval")
            reused = False
        wc.commit()
    except Exception:
        try:
            wc.rollback()
        except Exception:
            pass
        raise
    finally:
        wc.close()
    return {"request_id": request_id, "payload_sha256": digest,
            "prospect_id": prospect_id, "task_id": task_id, "lead_id": int(lead_id),
            "approved_url": exact_url, "status": "pending", "reused": reused}


def approve_native_request(request_id: int, confirm_hash: str, *, core=None, worker=None, driver=None):
    if core is None or worker is None or driver is None:
        loaded = load_runtime()
        core = core or loaded[0]; worker = worker or loaded[1]; driver = driver or loaded[2]
    wc = worker.connect()
    try:
        row = _get_worker_approval(wc, request_id)
        if row["status"] != "pending":
            raise HandoffError("Native approval is missing or no longer pending")
        body = _verify_native_approval(row, request_id, confirm_hash, driver)
    finally:
        wc.close()
    cc = core.connect()
    try:
        current = _current_binding(cc, body["prospect_id"], body["task_id"], body["approved_url"], driver)
        if current != body["binding_sha256"]:
            raise HandoffError("Exact Stage30R ownership tuple changed before approval")
    finally:
        cc.close()
    # Call the real existing worker approval function; no parallel approval API.
    worker.approve(SimpleNamespace(request_id=int(request_id), confirm_hash=confirm_hash))
    wc = worker.connect()
    try:
        row = _get_worker_approval(wc, request_id)
        if row["status"] != "approved":
            raise HandoffError("Native worker did not persist approved status")
        _verify_native_approval(row, request_id, confirm_hash, driver)
    finally:
        wc.close()
    cc = core.connect()
    try:
        current = _current_binding(cc, body["prospect_id"], body["task_id"], body["approved_url"], driver)
        if current != body["binding_sha256"]:
            raise HandoffError("Ownership changed during native approval; handoff remains blocked")
    finally:
        cc.close()
    return True


def android_open_url(exact_url: str, driver) -> bool:
    _validate_allowed_url(exact_url, driver)
    termux = shutil.which("termux-open-url")
    if termux:
        result = subprocess.run([termux, exact_url], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, timeout=25, check=False)
    else:
        am = shutil.which("am")
        if not am:
            raise HandoffError("Neither termux-open-url nor Android am launcher is available")
        result = subprocess.run([am, "start", "-a", "android.intent.action.VIEW", "-d", exact_url],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                timeout=25, check=False)
    return result.returncode == 0


def open_approved_request(request_id: int, confirm_hash: str, *, core=None, worker=None, driver=None, handoff=None):
    if core is None or worker is None or driver is None:
        loaded = load_runtime()
        core = core or loaded[0]; worker = worker or loaded[1]; driver = driver or loaded[2]
    cc = core.connect()
    wc = worker.connect()
    try:
        # Lock both existing databases while the exact tuple is checked and the
        # one-time consumption event is committed. There is no cross-DB claim of
        # atomicity; the worker event is the durable no-replay gate.
        cc.execute("BEGIN IMMEDIATE")
        wc.execute("BEGIN IMMEDIATE")
        row = _get_worker_approval(wc, request_id)
        if row["status"] != "approved":
            raise HandoffError("Native worker approval must be approved before browser handoff")
        body = _verify_native_approval(row, request_id, confirm_hash, driver)
        current = _current_binding(cc, body["prospect_id"], body["task_id"], body["approved_url"], driver)
        if current != body["binding_sha256"]:
            raise HandoffError("Exact prospect/task/URL ownership changed after approval")
        detail = f"request_id={int(request_id)}; sha256={confirm_hash}; prospect_id={body['prospect_id']}; task_id={body['task_id']}"
        prior = wc.execute("SELECT 1 FROM events WHERE event=? AND detail=?", (CONSUMED_EVENT, detail)).fetchone()
        if prior:
            raise HandoffError("This native approval has already been consumed; replay blocked")
        wc.execute("INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,?)",
                   (int(row["lead_id"]), CONSUMED_EVENT, detail, _now()))
        wc.commit()  # Durable consume before Android boundary; launch failure cannot replay.
        exact_url = body["approved_url"]
        result = (handoff or (lambda u: android_open_url(u, driver)))(exact_url)
        if result is not True:
            raise HandoffError("Android did not explicitly accept the handoff; approval remains consumed")
        cc.commit()
        return HANDOFF_STATUS
    except Exception:
        try: wc.rollback()
        except Exception: pass
        try: cc.rollback()
        except Exception: pass
        raise
    finally:
        wc.close(); cc.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("bindings", help="Read-only Stage30R binding inventory")
    r = sub.add_parser("request", help="Create/reuse a native worker approval for one exact binding")
    r.add_argument("--binding-id", type=int, required=True)
    r.add_argument("--lead-id", type=int, required=True,
                   help="Explicit native worker lead context; never inferred from prospect_id")
    a = sub.add_parser("approve", help="Revalidate tuple, then call existing coop_worker.approve")
    a.add_argument("--request-id", type=int, required=True); a.add_argument("--confirm-hash", required=True)
    o = sub.add_parser("open", help="Consume one approved native request and open the exact allowlisted URL")
    o.add_argument("--request-id", type=int, required=True); o.add_argument("--confirm-hash", required=True)
    args = ap.parse_args(argv)
    try:
        core, worker, driver = load_runtime()
        if args.cmd == "bindings":
            rows = list_bindings(core=core, driver=driver)
            if not rows: print("No Stage30R prospect/task bindings found.")
            for x in rows:
                print(f"Binding #{x['binding_id']} | prospect #{x['prospect_id']} | task #{x['task_id']} | {x['eligibility']}\n  {x['exact_url']}")
            return 0
        if args.cmd == "request":
            x = request_for_binding(args.binding_id, args.lead_id, core=core, worker=worker, driver=driver)
            print(f"NATIVE WORKER APPROVAL #{x['request_id']} — {x['status'].upper()}")
            print(f"Worker lead context: #{x['lead_id']} (explicitly supplied; not equated with prospect ID)")
            print(f"Prospect #{x['prospect_id']} / task #{x['task_id']}\nExact allowlisted URL: {x['approved_url']}")
            print(f"Native approval SHA-256: {x['payload_sha256']}")
            print("No browser opened. Review/approve in Coop's existing worker approval flow.")
            return 0
        if args.cmd == "approve":
            approve_native_request(args.request_id, args.confirm_hash, core=core, worker=worker, driver=driver)
            print(f"Native Coop approval #{args.request_id} verified and approved. No browser opened.")
            return 0
        print(open_approved_request(args.request_id, args.confirm_hash, core=core, worker=worker, driver=driver))
        print("Android handoff requested. The page remains under your control; Coop did not interact with it.")
        return 0
    except Exception as exc:
        print(f"BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
