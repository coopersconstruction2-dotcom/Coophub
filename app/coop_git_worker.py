#!/usr/bin/env python3
"""Read-only Git repository intake for explicitly designated Coop tasks."""
import os
import subprocess
from pathlib import Path


def git(repo, *args):
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"
    result = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(repo), *args],
        text=True, capture_output=True, timeout=20, env=env,
    )
    if result.returncode:
        raise RuntimeError(
            (result.stderr or result.stdout or "Git inspection failed").strip()[:600]
        )
    return result.stdout.strip()


def prepare(task_id, title, details):
    lines = details.splitlines()
    repo_value = None
    request_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped.casefold().startswith("repo=") and repo_value is None:
            repo_value = stripped[5:].strip()
        else:
            request_lines.append(line)

    if not repo_value:
        raise ValueError(
            "Task details must begin with repo=PATH, followed by the work request."
        )

    request = "\n".join(request_lines).strip()
    if not request:
        raise ValueError("No coding/research request was supplied after repo=PATH.")

    coop_root = (Path.home() / "coop").resolve(strict=True)
    app_root = (coop_root / "app").resolve()
    repo = Path(repo_value).expanduser().resolve(strict=True)

    if not repo.is_dir():
        raise ValueError("The supplied repository path is not a directory.")
    if repo != coop_root and coop_root not in repo.parents:
        raise ValueError("Repository must be inside the existing ~/coop directory.")
    if repo == app_root or app_root in repo.parents:
        raise ValueError("The live Coop application directory is not an eligible project.")

    if not (repo / ".git").exists():
        raise ValueError("The selected directory is not a Git repository.")

    actual_root = Path(git(repo, "rev-parse", "--show-toplevel")).resolve()
    if actual_root != repo:
        raise ValueError("Selected path is not the repository root.")

    branch = git(repo, "branch", "--show-current") or "(detached HEAD)"
    commit = git(repo, "log", "-1", "--format=%h %s")
    status = git(repo, "status", "--porcelain=v1", "--untracked-files=normal")
    tracked = git(repo, "ls-files").splitlines()
    remotes = git(repo, "remote").splitlines()

    report = [
        "COOP GIT INTAKE — READ ONLY",
        f"Task: #{int(task_id)} — {title}",
        f"Repository: {repo}",
        f"Branch: {branch}",
        f"Latest commit: {commit}",
        f"Tracked files: {len(tracked)}",
        f"Configured remotes: {', '.join(remotes) if remotes else '(none)'}",
        f"Working tree: {'DIRTY' if status else 'CLEAN'}",
        f"Changed/untracked entries: {len(status.splitlines())}",
        "",
        "REQUEST:",
        request[:3000],
        "",
        "SAFETY:",
        "- Repository inspection only.",
        "- No files edited or created in the repository.",
        "- No tests or project code executed.",
        "- No network access, fetch, push, or pull request.",
        "- No credentials or remote URLs displayed.",
        "- Owner review is required before any coding operation.",
    ]

    try:
        try:
            from coop_brain_task_adapter import review_waiting_task
        except ImportError:
            review_waiting_task = None
        brain_note = (review_waiting_task or (lambda *args, **kwargs: None))(int(task_id), title, details)
        report.extend(["", "BRAIN REVIEW:", str(brain_note)])
    except Exception as exc:
        report.extend([
            "",
            "BRAIN REVIEW NOT RUN:",
            f"{type(exc).__name__}: {exc}",
            "Owner review remains required.",
        ])

    return "\n".join(report)


if __name__ == "__main__":
    raise SystemExit(
        "This module is invoked by coop_tasks.py; it does not process tasks directly."
    )
