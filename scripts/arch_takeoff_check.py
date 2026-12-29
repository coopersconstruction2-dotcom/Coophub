from __future__ import annotations
import json
import math
import sys

def analyze_project(data: dict) -> dict:
    name = data.get("project_name", "Untitled Project")
    scale = data.get("scale", "residential")
    zones = data.get("zones", [])
    wet_rooms = [z for z in zones if z.get("wet_room")]
    total_area_sqft = sum(float(z.get("width_ft", 0)) * float(z.get("length_ft", 0)) for z in zones)
    total_perimeter_ft = sum(2 * (float(z.get("width_ft", 0)) + float(z.get("length_ft", 0))) for z in zones)
    wall_height_ft = float(data.get("wall_height_ft", 9.0))
    stud_spacing_in = float(data.get("stud_spacing_in", 16.0))
    waste_factor = float(data.get("waste_factor", 1.10))

    # Rough framing & drywall takeoffs (educational/planning estimates)
    studs_raw = (total_perimeter_ft * 12.0) / stud_spacing_in + len(zones) * 4
    studs_est = math.ceil(studs_raw * waste_factor)
    wall_area_sqft = total_perimeter_ft * wall_height_ft
    drywall_sheets_4x8 = math.ceil((wall_area_sqft / 32.0) * waste_factor)

    warnings = []
    if len(wet_rooms) >= 2:
        coords = [(float(z.get("x_ft", 0)), float(z.get("y_ft", 0))) for z in wet_rooms]
        max_span = max(
            math.hypot(x1 - x2, y1 - y2)
            for i, (x1, y1) in enumerate(coords)
            for x2, y2 in coords[i + 1 :]
        )
        if max_span > 24.0:
            warnings.append(
                f"Wet rooms are spread {max_span:.1f} ft apart; consider grouping wet walls/chases to shorten supply & DWV runs."
            )
    if not data.get("local_code_verified", False):
        warnings.append("Verify local city/county/state code amendments and licensed architect/PE requirements before permitting.")

    return {
        "project_name": name,
        "scale": scale,
        "zone_count": len(zones),
        "wet_room_count": len(wet_rooms),
        "total_area_sqft": round(total_area_sqft, 2),
        "estimated_wall_area_sqft": round(wall_area_sqft, 2),
        "estimated_studs": studs_est,
        "estimated_4x8_drywall_sheets": drywall_sheets_4x8,
        "warnings": warnings,
    }

if __name__ == "__main__":
    sample = {
        "project_name": "Coop Studio + Shop Test",
        "scale": "residential_plus_studio",
        "wall_height_ft": 10.0,
        "stud_spacing_in": 16.0,
        "waste_factor": 1.12,
        "local_code_verified": False,
        "zones": [
            {"name": "Main Living & Kitchen", "width_ft": 24, "length_ft": 28, "x_ft": 0, "y_ft": 0, "wet_room": True},
            {"name": "Bath & Utility", "width_ft": 10, "length_ft": 12, "x_ft": 6, "y_ft": 4, "wet_room": True},
            {"name": "Work / Fabrication Bay", "width_ft": 20, "length_ft": 24, "x_ft": 24, "y_ft": 0, "wet_room": False},
        ],
    }
    print(json.dumps(analyze_project(sample), indent=2))
