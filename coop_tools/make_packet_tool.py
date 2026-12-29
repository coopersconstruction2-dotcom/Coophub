import json
from datetime import datetime, timezone
from pathlib import Path
from tool_builder import stage_and_verify_tool

BASE_DIR = str(Path.home() / "coop/coop_tools")

CODE = '''import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def build_packet(target_name: str, role_or_offer: str, rate_or_terms: str, notes: str = "") -> dict:
    out_dir = Path.home() / "coop/packets"
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = "".join(c if c.isalnum() or c == "_" else "_" for c in target_name.lower()).strip("_") or "item"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    packet_path = out_dir / f"{slug}_{ts}.txt"

    content = [
        f"TARGET: {target_name}",
        f"ROLE_OR_OFFER: {role_or_offer}",
        f"RATE_OR_TERMS: {rate_or_terms}",
        f"CREATED_UTC: {datetime.now(timezone.utc).isoformat()}",
        "STATUS: READY_FOR_OWNER_REVIEW",
        "-" * 40,
        "SUMMARY / PITCH / ANSWERS:",
        notes or "Structured, detail-oriented execution with clear deliverables and Central Time availability.",
    ]
    packet_path.write_text("\\n".join(content) + "\\n", encoding="utf-8")
    return {"ok": True, "packet_path": str(packet_path), "target": target_name}


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(json.dumps({
            "ok": True,
            "usage": "python3 packet_builder.py <target_name> <role_or_offer> <rate_or_terms> [notes]"
        }))
    else:
        notes = sys.argv[4] if len(sys.argv) > 4 else ""
        print(json.dumps(build_packet(sys.argv[1], sys.argv[2], sys.argv[3], notes)))
'''

print(stage_and_verify_tool("packet_builder", CODE, base_dir=BASE_DIR))
