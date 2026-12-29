from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def prompts_dir() -> Path:
    return Path.home() / "coop/prompts"


def scripts_dir() -> Path:
    return Path.home() / "coop/scripts"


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
        content = f.read_text(encoding="utf-8").strip()
        size = f.stat().st_size
        total_bytes += size
        if not content or size == 0:
            empty_count += 1
    return total_bytes, empty_count


def print_stats(files: list[Path]) -> int:
    total_bytes, empty_count = check_prompts(files)
    total_lines = 0
    total_words = 0
    print("FILE                                       LINES   WORDS   BYTES")
    print("-" * 70)
    for f in files:
        text = f.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        words = len(text.split())
        size = f.stat().st_size
        total_lines += lines
        total_words += words
        print(f"{f.name:42s} {lines:5d} {words:7d} {size:7d}")
    print("-" * 70)
    print(f"TOTAL ({len(files)} files)                      {total_lines:5d} {total_words:7d} {total_bytes:7d} | empty={empty_count}")
    return 1 if empty_count else 0


def run_doctor(files: list[Path]) -> int:
    p_dir = prompts_dir()
    s_dir = scripts_dir()
    total_bytes, empty_count = check_prompts(files)
    print(f"Prompts dir : {p_dir} (exists={p_dir.exists()})")
    print(f"Scripts dir : {s_dir} (exists={s_dir.exists()})")
    print(f"Modules     : {len(files)} | Total bytes: {total_bytes} | Empty: {empty_count}")
    print("Try         : python3 ~/coop/scripts/coop_prompt_ctl.py all_domains_total --topic 'your topic' --lesson")
    return 1 if (not p_dir.exists() or not s_dir.exists() or empty_count or not files) else 0


def print_summary(files: list[Path]) -> int:
    total_bytes, empty_count = check_prompts(files)
    print(f"Coop Prompt Library | files={len(files)} | bytes={total_bytes} | empty={empty_count}")
    for f in files:
        first_line = next(
            (ln.lstrip("# ").strip() for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()),
            "",
        )
        print(f"  - {f.name:42s} {f.stat().st_size:5d}B  {first_line[:68]}")
    return 1 if empty_count else 0


def run_verify(files: list[Path]) -> int:
    total_bytes, empty_count = check_prompts(files)
    ok = bool(files) and empty_count == 0 and prompts_dir().exists() and scripts_dir().exists()
    print(f"VERIFY: ok={ok} | modules={len(files)} | bytes={total_bytes} | empty={empty_count}")
    return 0 if ok else 1


def build_lesson(topic: str, module_name: str, quick: bool = False) -> str:
    if quick:
        return (
            f"=== QUICK THREE-TIER ({module_name}) | {topic} ===\n"
            f"T1 Hook: Find the real load path and tightest choke point in '{topic}'.\n"
            f"T2 Breakdown: Trace root mechanics, incentives, timing lag, and failure modes; "
            "keep educational analysis separate from licensed CPA, legal, PE, or investment advice.\n"
            f"T3 Check: What breaks first in '{topic}' when pressure doubles?"
        )
    return (
        f"=== THREE-TIER LESSON ({module_name}) ===\n"
        f"Topic: {topic}\n\n"
        "Tier 1 — 60-Second Hook:\n"
        f"  Every system—structural, financial, athletic, or operational—only moves as cleanly as its "
        f"path to solid support and as fast as its tightest constraint when working on '{topic}'.\n\n"
        "Tier 2 — Master Breakdown:\n"
        f"  - Root mechanics & bottlenecks: Identify where pressure, weight, volume, or approval steps pile up in '{topic}', "
        "and connect front-end actions to back-end timing, incentives, and trade-offs.\n"
        "  - Common traps & failure modes: Watch for hidden choke points, delayed feedback/payouts, and unmonitored wear "
        "that look fine on paper until load spikes.\n"
        "  - Clear boundary: Educational analysis and system/workflow modeling—not licensed medical, CPA/tax, legal, "
        "real estate brokerage/appraisal, PE structural engineering, or regulated investment advice.\n\n"
        "Tier 3 — Teacher Check:\n"
        f"  In '{topic}', what is the single slowest step or weakest link right now, and how would you test or relieve it first?"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List, search, verify, or run 3-tier lessons/drills for Coop master prompts."
    )
    parser.add_argument("name", nargs="?", help="Prompt filename or prefix")
    parser.add_argument("--list", action="store_true", help="List available prompts")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run a self-test check across directories and prompt modules",
    )
    parser.add_argument(
        "--stat",
        action="store_true",
        help="Show line, word, and byte stats across all prompt modules",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show a compact table of all prompt modules and their headings",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output prompt module summary as JSON",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Run a quick environment and module health check",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Print the full combined master prompt across all saved modules",
    )
    parser.add_argument(
        "--search",
        metavar="TERM",
        help="Search across all prompt modules for a keyword or phrase",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify prompt files in ~/coop/prompts and show total size",
    )
    parser.add_argument(
        "--random-drill",
        action="store_true",
        help="Pick a random prompt module and print a 3-tier drill starter",
    )
    parser.add_argument(
        "--topic",
        metavar="TOPIC",
        help="Specific topic or scenario for a 3-tier drill or lesson",
    )
    parser.add_argument(
        "--lesson",
        action="store_true",
        help="Print a complete Three-Tier lesson for --topic (or a default topic)",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Print a compact, direct Three-Tier breakdown for --topic",
    )
    parser.add_argument(
        "--teach",
        action="store_true",
        help="Alias for --lesson: print a Three-Tier lesson for --topic",
    )
    parser.add_argument(
        "--drill",
        action="store_true",
        help="Print a 3-tier teaching starter prompt for the selected role",
    )
    args = parser.parse_args()

    files = list_prompts()
    if args.verify:
        return run_verify(files)

    if args.doctor:
        return run_doctor(files)

    if not files:
        print(f"No prompt files found in {prompts_dir()}")
        return 1

    if args.stat:
        return print_stats(files)

    if args.summary:
        return print_summary(files)

    if args.json:
        total_bytes, empty_count = check_prompts(files)
        payload = {
            "modules_count": len(files),
            "total_bytes": total_bytes,
            "empty_count": empty_count,
            "modules": [{"name": f.name, "bytes": f.stat().st_size} for f in files],
        }
        print(json.dumps(payload, indent=2))
        return 1 if empty_count else 0

    if args.check:
        total_bytes, empty_count = check_prompts(files)
        print(f"Modules: {len(files)} | Total bytes: {total_bytes} | Empty: {empty_count}")
        return 1 if empty_count else 0

    if args.search:
        hits = search_prompts(args.search, files)
        print(f"Matches for '{args.search}': {len(hits)}")
        for path, line_no, text in hits[:40]:
            print(f"  {path.name}:{line_no}: {text}")
        return 0

    if args.random_drill:
        chosen = random.choice(files)
        print(f"Selected module: {chosen.name}\n")
        print(chosen.read_text(encoding="utf-8").rstrip())
        topic_line = f" on '{args.topic}'" if args.topic else ""
        print(
            f"\n---\nStarter Drill{topic_line}: Teach a real-world example using "
            "Tier 1 (60-Second Hook), Tier 2 (Master Breakdown), and Tier 3 (Teacher Check)."
        )
        return 0

    if args.all:
        for idx, f in enumerate(files):
            if idx:
                print("\n" + "=" * 60 + "\n")
            print(f"### MODULE: {f.name}\n")
            print(f.read_text(encoding="utf-8").rstrip())
        if args.quick or args.lesson or args.teach:
            print(
                "\n"
                + build_lesson(
                    args.topic or "first-principles trade-offs",
                    "ALL_MODULES",
                    quick=args.quick,
                )
            )
        elif args.drill:
            topic_line = f" on '{args.topic}'" if args.topic else ""
            print(
                f"\n---\nStarter Drill{topic_line}: Teach a real-world example using "
                "Tier 1 (60-Second Hook), Tier 2 (Master Breakdown), and Tier 3 (Teacher Check)."
            )
        return 0

    if args.list or not args.name:
        for f in files:
            print(f"{f.name} ({f.stat().st_size} bytes)")
        return 0

    match = find_prompt(args.name, files)
    if not match:
        print(f"No prompt matching '{args.name}'. Available:")
        for f in files:
            print(f"  - {f.name}")
        return 1

    print(match.read_text(encoding="utf-8").rstrip())
    if args.quick or args.lesson or args.teach:
        print(
            "\n"
            + build_lesson(
                args.topic or f"core mechanics of {match.stem}",
                match.name,
                quick=args.quick,
            )
        )
    elif args.drill or args.topic:
        topic_line = f" on '{args.topic}'" if args.topic else ""
        print(
            f"\n---\nStarter Drill{topic_line}: Teach a real-world example using "
            "Tier 1 (60-Second Hook), Tier 2 (Master Breakdown), and Tier 3 (Teacher Check)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
