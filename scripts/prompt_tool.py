#!/usr/bin/env python3
from collections import Counter
from pathlib import Path
import argparse
import random
import shutil
import subprocess
import sys


def prompts_dir() -> Path:
    return Path.home() / "coop/prompts"


def list_prompts() -> list[Path]:
    d = prompts_dir()
    return sorted(d.glob("*.md")) if d.exists() else []


def find_prompt(query: str, files: list[Path]) -> Path | None:
    q = query.strip().lower()
    if not q:
        return None
    for f in files:
        if f.name.lower() == q or f.stem.lower() == q:
            return f
    for f in files:
        if f.name.lower().startswith(q) or f.stem.lower().startswith(q):
            return f
    for f in files:
        if q in f.name.lower():
            return f
    return None


def search_prompts(term: str, files: list[Path]) -> list[tuple[Path, int, str]]:
    needle = term.strip().lower()
    hits: list[tuple[Path, int, str]] = []
    if not needle:
        return hits
    for f in files:
        for idx, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
            if needle in line.lower():
                hits.append((f, idx, line.strip()))
    return hits


def check_prompts(files: list[Path]) -> tuple[int, int]:
    total_bytes = 0
    empty_count = 0
    for f in files:
        text = f.read_text(encoding="utf-8")
        size = f.stat().st_size
        total_bytes += size
        if not text.strip() or size == 0:
            empty_count += 1
    return total_bytes, empty_count


def run_clean_check(files: list[Path]) -> int:
    total_bytes, empty_count = check_prompts(files)
    trailing_ws_files = sum(
        1
        for f in files
        if any(line != line.rstrip(" \t") for line in f.read_text(encoding="utf-8").splitlines())
    )
    print(
        f"CLEAN_CHECK: files={len(files)} | bytes={total_bytes} | "
        f"empty={empty_count} | trailing_ws_files={trailing_ws_files}"
    )
    return 1 if empty_count else 0


def fix_trailing_ws(files: list[Path]) -> int:
    fixed_files = 0
    for f in files:
        raw = f.read_text(encoding="utf-8")
        lines = raw.splitlines()
        cleaned_lines = [line.rstrip(" \t") for line in lines]
        if cleaned_lines != lines:
            ending = "\n" if raw.endswith("\n") else ""
            f.write_text("\n".join(cleaned_lines) + ending, encoding="utf-8")
            fixed_files += 1
    print(f"FIXED_TRAILING_WS: updated_files={fixed_files}")
    return 0


def print_stats(files: list[Path]) -> int:
    total_bytes, empty_count = check_prompts(files)
    total_lines = 0
    total_words = 0
    total_label = f"TOTAL ({len(files)} files)"
    col_w = max([len(f.name) for f in files] + [len(total_label), 4]) + 2
    row_w = col_w + 24

    print(f"{'FILE':<{col_w}} {'LINES':>6} {'WORDS':>7} {'BYTES':>7}")
    for f in files:
        text = f.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        words = len(text.split())
        size = f.stat().st_size
        total_lines += lines
        total_words += words
        print(f"{f.name:<{col_w}} {lines:>6} {words:>7} {size:>7}")
    print("-" * row_w)
    print(f"{total_label:<{col_w}} {total_lines:>6} {total_words:>7} {total_bytes:>7}")
    return 1 if empty_count else 0


def copy_to_clipboard(text: str) -> bool:
    cmd = shutil.which("termux-clipboard-set")
    if not cmd:
        return False
    res = subprocess.run([cmd], input=text, text=True, capture_output=True)
    return res.returncode == 0


def format_pick(chosen: Path) -> str:
    lines = [ln.strip() for ln in chosen.read_text(encoding="utf-8").splitlines() if ln.strip()]
    title = lines[0].lstrip("#").strip() if lines else chosen.stem
    prose = [ln.lstrip("-* ").strip() for ln in lines[1:] if not ln.startswith("#") and not ln[:1].isdigit()]
    summary = prose[0] if prose else "Connect front-end action to back-end mechanics and real-world frictions."
    trap = prose[1] if len(prose) > 1 else "Skipping edge cases, cash/time timing, or boundary conditions."

    return "\n".join([
        f"SELECTED: {chosen.name} ({chosen})",
        "=" * 60,
        "Tier 1: 60-Second Hook",
        f"- Focus: {title}",
        f"- Plain-English Intuition: {summary}",
        "",
        "Tier 2: Master Breakdown",
        "- Mechanics & Trade-offs: Trace inputs, bottlenecks, constraints, and real-world frictions.",
        f"- Common Trap: {trap}",
        "",
        "Tier 3: Teacher Check",
        f"- Prompt Check: Explain how '{title}' works end-to-end and what breaks first under stress.",
    ])


def run_pick(files: list[Path], query: str | None, random_pick: bool, copy_flag: bool) -> int:
    if not files:
        print("No prompt files found in ~/coop/prompts", file=sys.stderr)
        return 1

    chosen = random.choice(files) if (random_pick or not query) else find_prompt(query, files)
    if not chosen:
        print(f"No prompt matching '{query}'", file=sys.stderr)
        return 1

    output = format_pick(chosen)
    print(output)
    if copy_flag:
        if copy_to_clipboard(output):
            print("\nCLIPBOARD: Copied starter to clipboard.")
        else:
            print("\nCLIPBOARD: termux-clipboard-set not available.", file=sys.stderr)
    return 0


def install_launcher() -> Path:
    bin_dir = Path.home() / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    launcher = bin_dir / "prompt_tool"
    target = Path(__file__).resolve()
    launcher.write_text(f"#!/usr/bin/env bash\nexec python3 \"{target}\" \"$@\"\n", encoding="utf-8")
    launcher.chmod(0o755)
    return launcher


def print_list(files: list[Path]) -> int:
    if not files:
        print("No prompt files found in ~/coop/prompts", file=sys.stderr)
        return 1
    for idx, f in enumerate(files, start=1):
        lines = [ln.strip() for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        title = lines[0].lstrip("#").strip() if lines else f.stem
        print(f"{idx:2d}. {f.name} — {title}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage ~/coop/prompts Markdown files.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("clean", help="Check for empty files or trailing whitespace")
    sub.add_parser("fix", help="Strip trailing spaces/tabs from prompt files")
    sub.add_parser("list", help="List prompt files with titles")
    sub.add_parser("stats", help="Show line, word, and byte counts")
    p_path = sub.add_parser("path", help="Install or check ~/bin/prompt_tool launcher")
    p_path.add_argument("--install", action="store_true", help="Create ~/bin/prompt_tool launcher")

    p_show = sub.add_parser("show", help="Print a matched prompt file")
    p_show.add_argument("query")
    p_show.add_argument("--copy", action="store_true", help="Copy prompt content to clipboard")

    p_find = sub.add_parser("find", help="Find a prompt file by name or prefix")
    p_find.add_argument("query")

    p_search = sub.add_parser("search", help="Search prompt contents case-insensitively")
    p_search.add_argument("term")
    p_search.add_argument("--count", action="store_true", help="Show match counts per file")

    p_pick = sub.add_parser("pick", help="Select a prompt and print a Three-Tier Teaching starter")
    p_pick.add_argument("query", nargs="?", default=None)
    p_pick.add_argument("--random", action="store_true", help="Pick a random prompt file")
    p_pick.add_argument("--copy", action="store_true", help="Copy starter to clipboard")

    args = parser.parse_args()
    files = list_prompts()

    if args.command == "clean":
        return run_clean_check(files)
    if args.command == "fix":
        return fix_trailing_ws(files)
    if args.command == "path":
        bin_dir = Path.home() / "bin"
        launcher = bin_dir / "prompt_tool"
        if args.install:
            launcher = install_launcher()
            print(f"INSTALLED: {launcher}")
        else:
            print(f"LAUNCHER: {launcher} (exists={launcher.exists()})")
        import os
        path_parts = os.environ.get("PATH", "").split(":")
        if str(bin_dir) not in path_parts:
            print(f"ADD_TO_PATH: export PATH=\"{bin_dir}:$PATH\"")
        else:
            print("PATH_STATUS: ~/bin is already in PATH")
        return 0
    if args.command == "list":
        return print_list(files)
    if args.command == "stats":
        return print_stats(files)
    if args.command == "show":
        match = find_prompt(args.query, files)
        if not match:
            print(f"No prompt matching '{args.query}'", file=sys.stderr)
            return 1
        content = match.read_text(encoding="utf-8")
        print(content, end="")
        if args.copy:
            if copy_to_clipboard(content):
                print("\nCLIPBOARD: Copied prompt to clipboard.")
            else:
                print("\nCLIPBOARD: termux-clipboard-set not available.", file=sys.stderr)
        return 0
    if args.command == "find":
        match = find_prompt(args.query, files)
        if match:
            print(match)
            return 0
        print(f"No prompt matching '{args.query}'", file=sys.stderr)
        return 1
    if args.command == "search":
        hits = search_prompts(args.term, files)
        if args.count:
            counts = Counter(path.name for path, _, _ in hits)
            for fname, cnt in sorted(counts.items()):
                print(f"{fname}: {cnt}")
            print(f"TOTAL_HITS: {len(hits)} across {len(counts)} files")
            return 0 if hits else 1
        for path, line_no, line in hits:
            print(f"{path.name}:{line_no}: {line}")
        return 0 if hits else 1
    if args.command == "pick":
        return run_pick(files, args.query, args.random, args.copy)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
