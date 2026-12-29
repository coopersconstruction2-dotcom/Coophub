#!/usr/bin/env python3
import argparse, hashlib, json, os, pathlib, subprocess, sys

def verify_receipt(receipt_path: pathlib.Path, branch_ref: str) -> int:
    rec = json.loads(receipt_path.read_text())
    schema_path = f"{branch_ref}:monetization-kit/schemas/signed_receipt.example.json"
    raw = subprocess.check_output(["git", "show", schema_path])
    expected = hashlib.sha256(raw).hexdigest()
    actual = rec.get("artifact_sha256")
    if actual == expected:
        print(f"MATCH: {receipt_path} ({actual})")
        return 0
    print(f"MISMATCH: actual={actual} expected={expected}", file=sys.stderr)
    return 1

def main():
    p = argparse.ArgumentParser(description="Generate or verify a SHA-256 signed receipt from COOP schema.")
    p.add_argument("--run-id", default="run_20261224_001")
    p.add_argument("--tenant-id", default="coop_clone_01")
    p.add_argument("--rail-mode", default="baseline_demo_verified")
    p.add_argument("--ref", dest="branch_ref", default="HEAD")
    p.add_argument("--out", default="")
    p.add_argument("--verify", default="", help="Path to an existing receipt JSON to verify against schema hash.")
    args = p.parse_args()

    if args.verify:
        sys.exit(verify_receipt(pathlib.Path(args.verify), args.branch_ref))

    schema_path = f"{args.branch_ref}:monetization-kit/schemas/signed_receipt.example.json"
    raw = subprocess.check_output(["git", "show", schema_path])
    data = json.loads(raw.decode())
    data["run_id"] = args.run_id
    data["tenant_id"] = args.tenant_id
    data["rail_mode"] = args.rail_mode
    data["artifact_sha256"] = hashlib.sha256(raw).hexdigest()

    if args.out:
        out = pathlib.Path(args.out)
    else:
        tmp_dir = pathlib.Path(os.environ.get("TMPDIR") or (pathlib.Path.home() / ".cache"))
        tmp_dir.mkdir(parents=True, exist_ok=True)
        out = tmp_dir / "coop_demo_receipt.json"

    out.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Wrote {out}")

if __name__ == "__main__":
    main()
