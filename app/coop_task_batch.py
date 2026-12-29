import argparse
import csv
import json
from pathlib import Path


def load_records(input_path: Path) -> list[dict]:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    suffix = input_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON input must contain a list of task records.")
        return data
    if suffix == ".csv":
        with input_path.open("r", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    raise ValueError("Unsupported format. Use a .csv or .json file.")


def summarize_records(records: list[dict], default_rate: float) -> dict:
    valid_count = 0
    invalid_count = 0
    total_payout = 0.0
    for idx, row in enumerate(records, start=1):
        task_id = str(row.get("id") or row.get("task_id") or "").strip()
        status = str(row.get("status") or "").strip().lower()
        raw_amt = row.get("payout") or row.get("amount") or default_rate
        try:
            amt = float(raw_amt)
        except (TypeError, ValueError):
            amt = 0.0
        if task_id and status in {"approved", "completed", "done", "verified"} and amt > 0:
            valid_count += 1
            total_payout += amt
        else:
            invalid_count += 1
            print(f"[SKIP] Row {idx}: missing id/payout or unapproved status ('{status}')")
    return {
        "total_rows": len(records),
        "valid_approved_rows": valid_count,
        "skipped_rows": invalid_count,
        "total_approved_payout": round(total_payout, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate & summarize Coop task/payout records.")
    parser.add_argument("--input", required=True, help="Path to input .csv or .json file")
    parser.add_argument("--rate", type=float, default=25.0, help="Fallback payout rate per approved row")
    parser.add_argument("--out", default="coop_batch_summary.json", help="Output summary JSON path")
    args = parser.parse_args()

    records = load_records(Path(args.input))
    summary = summarize_records(records, args.rate)
    out_path = Path(args.out)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
