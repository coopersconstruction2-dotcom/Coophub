from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip().lower()).strip("-")
    return slug or "deliverable"


def handle_deliverable_pack(payload: dict[str, Any]) -> dict[str, Any]:
    outbox_dir = Path.home() / "coop" / "outbox"
    outbox_dir.mkdir(parents=True, exist_ok=True)

    title = str(payload.get("title") or "Coop Work Deliverable").strip()
    client = str(payload.get("client") or "General / Review").strip()
    mode = str(payload.get("mode") or "social").strip().lower()
    notes = str(payload.get("notes") or "").strip()
    raw_items = payload.get("items") or []

    cleaned_items: list[str] = []
    seen: set[str] = set()
    if isinstance(raw_items, list):
        for item in raw_items:
            val = str(item).strip()
            key = val.lower()
            if val and key not in seen:
                seen.add(key)
                cleaned_items.append(val)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = outbox_dir / f"{_slugify(title)}_{stamp}.md"

    lines = [
        f"# {title}",
        "",
        f"- **Generated (UTC):** {datetime.now(timezone.utc).isoformat()}",
        f"- **Target / Client:** {client}",
        f"- **Mode:** {mode}",
        f"- **Unique Items:** {len(cleaned_items)}",
        "",
    ]
    if notes:
        lines.extend(["## Notes & Scope", "", notes, ""])

    lines.extend(["## Draft Deliverable Blocks (For Owner Review)", ""])
    if cleaned_items:
        for idx, item in enumerate(cleaned_items, start=1):
            lines.append(f"### {idx}. {item}")
            if mode == "qa_spec":
                lines.extend([
                    f"- **Verification Target:** Validate `{item}` across representative and edge-case inputs for {client}.",
                    "- **Pass Criteria:** Deterministic output matches expected schema/behavior with zero unhandled exceptions.",
                    "- **Review Check:** Confirm test fixtures, assertions, and logging fields before sharing.",
                ])
            elif mode == "data_cleanup":
                lines.extend([
                    f"- **Normalized Entry:** `{item}` (trimmed & deduplicated for {client})",
                    "- **Cleanup Rule:** Standardize casing, strip stray whitespace/symbols, and verify no missing required fields.",
                    "- **Review Check:** Spot-check source accuracy and edge-case formatting before delivery.",
                ])
            elif mode == "outreach_pitch":
                lines.extend([
                    f"- **Pitch Angle:** Quick help with `{item}` for {client}—clear scope, fast turnaround, and ready-to-use output.",
                    "- **Value Hook:** Saves manual prep time with a structured draft you can approve in minutes.",
                    "- **Review Check:** Verify recipient contact details, pricing/terms, and timing before sending.",
                ])
            else:
                lines.extend([
                    f"- **Draft Hook / Post:** Fresh {item.lower()} at {client} — stop by or message us for today's details.",
                    "- **Call to Action:** Reply or visit to claim / book while availability lasts.",
                    "- **Review Check:** Confirm accurate pricing, hours, or offer details before sending.",
                ])
            lines.append("")
    else:
        lines.extend(["- (No items provided)", ""])

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "status": "ok",
        "deliverable_path": str(out_path),
        "item_count": len(cleaned_items),
        "mode": mode,
        "client": client,
    }


if __name__ == "__main__":
    sample = handle_deliverable_pack(
        {
            "title": "Lead & Catalog Cleanup Sample",
            "client": "Sample Client",
            "mode": "data_cleanup",
            "notes": "Normalized local items ready for review.",
            "items": ["  Menu Item A  ", "menu item a", "Contact / Hours Check"],
        }
    )
    print(json.dumps(sample, indent=2))
