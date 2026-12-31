import ast
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timezone

DEFAULT_BASE = Path(__file__).resolve().parent

BLOCKED_IMPORTS = {
    "subprocess", "socket", "ctypes", "pickle",
    "pty", "multiprocessing", "importlib"
}
BLOCKED_CALLS = {
    "eval", "exec", "compile", "__import__", "system",
    "popen", "spawn", "spawnl", "spawnv"
}


def now():
    return datetime.now(timezone.utc).isoformat()


def safe_name(name):
    if not isinstance(name, str) or not re.fullmatch(
        r"[A-Za-z0-9_]{1,64}", name
    ):
        raise ValueError("Use 1-64 letters, numbers, or underscores.")
    return name.lower()


def directories(base_dir):
    root = Path(base_dir).expanduser().resolve()
    staging = root / "staging"
    active = root / "active"
    versions = root / "versions"

    for folder in (staging, active, versions):
        folder.mkdir(parents=True, exist_ok=True)

    return staging, active, versions


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    except Exception:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
        raise


def screen_code(code):
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"Syntax error at line {exc.lineno}: {exc.msg}"]

    findings = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                root = item.name.split(".")[0]
                if root in BLOCKED_IMPORTS:
                    findings.add(f"Blocked import: {root}, line {node.lineno}")

        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in BLOCKED_IMPORTS:
                findings.add(f"Blocked import: {root}, line {node.lineno}")

        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                if func.id in BLOCKED_CALLS:
                    findings.add(f"Blocked call: {func.id}, line {node.lineno}")
            elif isinstance(func, ast.Attribute):
                if func.attr.lower() in BLOCKED_CALLS:
                    findings.add(f"Blocked call: {func.attr}, line {node.lineno}")

    return sorted(findings)


def stage_tool(tool_name, code, base_dir=DEFAULT_BASE,
               replace_staged=False):
    try:
        name = safe_name(tool_name)

        if not isinstance(code, str) or not code.strip():
            return {"ok": False, "error": "Empty tool code."}

        staging, _, _ = directories(base_dir)
        staged = staging / f"{name}.py"
        manifest_file = staging / f"{name}.json"

        if staged.exists() and not replace_staged:
            return {
                "ok": False,
                "error": "Staged version already exists. Review it or explicitly replace it."
            }

        findings = screen_code(code)
        if findings and findings[0].startswith("Syntax error"):
            return {"ok": False, "error": findings[0]}

        data = code.encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()

        atomic_write(staged, data)

        manifest = {
            "tool_name": name,
            "status": "READY_FOR_OWNER_REVIEW",
            "created_utc": now(),
            "sha256": digest,
            "bytes": len(data),
            "static_findings": findings,
            "execution_performed": False,
            "security_note": "Static screening only; this is NOT a sandbox."
        }

        atomic_write(
            manifest_file,
            (json.dumps(manifest, indent=2) + "\n").encode()
        )

        return {
            "ok": True,
            "status": manifest["status"],
            "staged_path": str(staged),
            "manifest_path": str(manifest_file),
            "sha256": digest,
            "static_findings": findings,
            "approval_phrase": f"ACTIVATE COOP TOOL {name} {digest}",
            "execution_performed": False
        }

    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def stage_and_verify_tool(tool_name, code, base_dir=DEFAULT_BASE):
    # Compatibility with the old function name.
    # It now stages and screens only; it never executes or activates.
    return stage_tool(tool_name, code, base_dir)


def review_tool(tool_name, base_dir=DEFAULT_BASE):
    try:
        name = safe_name(tool_name)
        staging, _, _ = directories(base_dir)
        staged = staging / f"{name}.py"
        manifest_file = staging / f"{name}.json"

        if not staged.is_file() or not manifest_file.is_file():
            return {"ok": False, "error": "Staged tool not found."}

        manifest = json.loads(manifest_file.read_text())
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()

        if digest != manifest.get("sha256"):
            return {"ok": False, "error": "Staged code hash mismatch."}

        return {
            "ok": True,
            "tool_name": name,
            "status": manifest["status"],
            "sha256": digest,
            "static_findings": manifest["static_findings"],
            "approval_phrase": f"ACTIVATE COOP TOOL {name} {digest}",
            "security_note": manifest["security_note"]
        }

    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def activate_tool(tool_name, confirmation, base_dir=DEFAULT_BASE):
    try:
        name = safe_name(tool_name)
        staging, active, versions = directories(base_dir)

        staged = staging / f"{name}.py"
        manifest_file = staging / f"{name}.json"
        target = active / f"{name}.py"

        if not staged.is_file() or not manifest_file.is_file():
            return {"ok": False, "error": "No staged tool found."}

        manifest = json.loads(manifest_file.read_text())
        data = staged.read_bytes()
        digest = hashlib.sha256(data).hexdigest()

        if digest != manifest.get("sha256"):
            return {"ok": False, "error": "Code changed after review."}

        required = f"ACTIVATE COOP TOOL {name} {digest}"

        if confirmation != required:
            return {
                "ok": False,
                "error": "Exact owner confirmation required.",
                "required_confirmation": required
            }

        if manifest.get("static_findings"):
            return {
                "ok": False,
                "error": "Static screening findings prevent activation.",
                "findings": manifest["static_findings"]
            }

        fresh_findings = screen_code(data.decode("utf-8"))
        if fresh_findings:
            return {"ok": False, "error": "Final screening failed.",
                    "findings": fresh_findings}

        backup = None

        if target.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = versions / f"{name}.{stamp}.{digest[:12]}.py"
            shutil.copy2(target, backup)

        atomic_write(target, data)

        manifest["status"] = "ACTIVE"
        manifest["activated_utc"] = now()
        manifest["previous_version_backup"] = str(backup) if backup else None

        atomic_write(
            manifest_file,
            (json.dumps(manifest, indent=2) + "\n").encode()
        )

        return {
            "ok": True,
            "status": "ACTIVE",
            "active_path": str(target),
            "backup_path": str(backup) if backup else None,
            "note": "Activation does not execute or sandbox-test the code."
        }

    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def rollback_tool(tool_name, backup_path, base_dir=DEFAULT_BASE):
    try:
        name = safe_name(tool_name)
        _, active, versions = directories(base_dir)

        source = Path(backup_path).expanduser().resolve()

        if source.parent != versions.resolve():
            return {"ok": False, "error": "Backup must be inside versions."}

        if not source.is_file() or not source.name.startswith(name + "."):
            return {"ok": False, "error": "Backup does not match tool."}

        code = source.read_bytes()
        findings = screen_code(code.decode("utf-8"))

        if findings:
            return {"ok": False, "error": "Backup failed screening.",
                    "findings": findings}

        target = active / f"{name}.py"
        previous = None

        if target.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            previous = versions / f"{name}.{stamp}.pre-rollback.{digest[:12]}.py"
            shutil.copy2(target, previous)

        atomic_write(target, code)

        return {
            "ok": True,
            "status": "ROLLED_BACK",
            "active_path": str(target),
            "restored_from": str(source),
            "previous_active_backup": str(previous) if previous else None
        }

    except Exception as exc:
        return {"ok": False, "error": str(exc)}


if __name__ == "__main__":
    print(json.dumps({
        "ok": True,
        "builder": "Coop Controlled Tool Builder",
        "workflow": [
            "stage_tool",
            "review_tool",
            "activate_tool",
            "rollback_tool"
        ],
        "automatic_execution": False,
        "automatic_activation": False,
        "security_note": "Static screening is not a sandbox."
    }, indent=2))
