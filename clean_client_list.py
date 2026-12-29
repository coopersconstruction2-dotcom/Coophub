import csv
import sys
from datetime import datetime, timezone
from pathlib import Path


def clean_text(val) -> str:
    return " ".join(str(val or "").split()).strip()


def run_cleanup(input_csv: Path, out_dir: Path) -> tuple[Path, Path, dict]:
    if not input_csv.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    with input_csv.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        raw_rows = list(reader)

    name_col = next((c for c in fieldnames if c.strip().lower() in {"name", "business_name", "client_name", "title"}), fieldnames[0] if fieldnames else "name")
    contact_col = next((c for c in fieldnames if c.strip().lower() in {"phone", "email", "contact", "url"}), None)
    rail_col = next((c for c in fieldnames if c.strip().lower() in {"rail", "channel", "payment_rail"}), None)

    seen = set()
    clean_rows = []
    flagged = []
    duplicates_removed = 0

    out_fields = [name_col]
    if contact_col and contact_col not in out_fields:
        out_fields.append(contact_col)
    if rail_col and rail_col not in out_fields:
        out_fields.append(rail_col)
    for c in fieldnames:
        if c not in out_fields:
            out_fields.append(c)

    for idx, r in enumerate(raw_rows, start=1):
        row_clean = {k: clean_text(v) for k, v in r.items()}
        name_val = clean_text(row_clean.get(name_col, ""))
        if name_val:
            row_clean[name_col] = name_val.title()

        contact_val = clean_text(row_clean.get(contact_col, "")) if contact_col else ""
        if not name_val:
            flagged.append((idx, "missing_name", row_clean))
            continue

        dedup_key = (name_val.lower(), contact_val.lower())
        if dedup_key in seen:
            duplicates_removed += 1
            continue
        seen.add(dedup_key)

        if contact_col and not contact_val:
            flagged.append((idx, f"missing_{contact_col}", row_clean))

        clean_rows.append({k: row_clean.get(k, "") for k in out_fields})

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stem = input_csv.stem
    cleaned_path = out_dir / f"{stem}_cleaned_{stamp}.csv"
    report_path = out_dir / f"{stem}_qa_report_{stamp}.txt"

    with cleaned_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields)
        writer.writeheader()
        writer.writerows(clean_rows)

    summary = {
        "input_rows": len(raw_rows),
        "clean_unique_rows": len(clean_rows),
        "duplicates_removed": duplicates_removed,
        "flagged_count": len(flagged),
        "flagged": flagged,
    }

    report_lines = [
        f"QA & Cleanup Report ({stamp})",
        f"Source file: {input_csv}",
        f"Output CSV: {cleaned_path}",
        f"Input rows: {summary['input_rows']}",
        f"Clean unique rows: {summary['clean_unique_rows']}",
        f"Duplicates removed: {summary['duplicates_removed']}",
        f"Flagged rows: {summary['flagged_count']}",
    ]
    for fl in flagged:
        report_lines.append(f"  - Row {fl[0]} [{fl[1]}]: {fl[2]}")
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    return cleaned_path, report_path, summary


if __name__ == "__main__":
    home = Path.home()
    out_dir = home / "coop" / "outbox"
    if len(sys.argv) > 1:
        inp = Path(sys.argv[1]).expanduser()
    else:
        candidates = sorted(out_dir.glob("sample_cleaned_list_*.csv"))
        if not candidates:
            raise SystemExit("Usage: python3 ~/coop/clean_client_list.py <path/to/file.csv>")
        inp = candidates[-1]

    cleaned_file, report_file, stats = run_cleanup(inp, out_dir)
    print("Cleaned CSV:", cleaned_file)
    print("QA Report:  ", report_file)
    print(f"Stats: input={stats['input_rows']} | clean={stats['clean_unique_rows']} | dupes={stats['duplicates_removed']} | flagged={stats['flagged_count']}")
