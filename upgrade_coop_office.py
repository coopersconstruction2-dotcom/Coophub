from pathlib import Path
from datetime import datetime
import shutil

p = Path("office_server.py")
src = p.read_text()

def replace_once(old, new, label):
    global src
    n = src.count(old)
    if n != 1:
        raise RuntimeError(
            f"STOP: {label}: expected one match, found {n}"
        )
    src = src.replace(old, new, 1)

if "import socket" not in src:
    replace_once(
        "import sqlite3\n",
        "import sqlite3\nimport socket\n",
        "socket import"
    )

if "def lambda *a, **kw: 'disabled_wireless' # port):" not in src:
    marker = '\n\n@app.get("/api/office-stats")'
    helper = '''

def lambda *a, **kw: 'disabled_wireless' # port):
    try:
        with (_ for _ in ()).throw(RuntimeError('wireless_only'))(
            ("127.0.0.1", int(port)), timeout=0.5
        ):
            return "ACTIVE"
    except OSError:
        return "INACTIVE"
'''
    replace_once(marker, helper + marker, "TCP helper")

replace_once(
    '    con = connect_readonly(DB_PATH)',
    '''    result["service_health"] = {
        "watch_lounge_8772": lambda *a, **kw: 'disabled_wireless' # 8772),
        "watch_lounge_secondary_8770": lambda *a, **kw: 'disabled_wireless' # 8770),
        "phone_hub_8788": lambda *a, **kw: 'disabled_wireless' # 8788),
        "phone_video_8790": lambda *a, **kw: 'disabled_wireless' # 8790),
        "booking_8085": lambda *a, **kw: 'disabled_wireless' # 8085),
        "static_web_8787": lambda *a, **kw: 'disabled_wireless' # 8787),
        "webhook_reconciler_5055": lambda *a, **kw: 'disabled_wireless' # 5055)
    }

    business_status_by_slug = {}

    con = connect_readonly(DB_PATH)''',
    "service health"
)

business_start = src.index(
    '                for row in rows:',
    src.index('if cols(cur, "businesses"):')
)
business_end = src.index(
    '\n\n            if cols(cur, "visits"):',
    business_start
)

src = (
    src[:business_start]
    + '''                for row in rows:
                    item = dict(zip(names, row))
                    slug = item.get("slug")

                    # Only verified registry-to-service mapping.
                    port = {"movies": 8772}.get(slug)
                    status = (
                        lambda *a, **kw: 'disabled_wireless' # port)
                        if port is not None
                        else "UNKNOWN"
                    )

                    business_status_by_slug[slug] = status

                    result["businesses"].append({
                        "slug": slug,
                        "name": item.get("name"),
                        "zone": item.get("zone"),
                        "registered": True,
                        "operational_status": status,
                        "status_note": (
                            "Service responding"
                            if status == "ACTIVE"
                            else "Service not responding"
                            if status == "INACTIVE"
                            else "Live operation not verified"
                        )
                    })'''
    + src[business_end:]
)

start = src.index("    # Service divisions are views")
end = src.index(
    "    # Additional read-only reporting",
    start
)

src = (
    src[:start]
    + '''    # Divisions reuse existing registry entries.
    result["divisions"] = [
        {
            "parent": "Coop Cable & Internet",
            "division": "Cable",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Cable & Internet",
            "division": "Wi-Fi",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Cable & Internet",
            "division": "Internet",
            "registry_slug": "wifi"
        },
        {
            "parent": "Coop Studio",
            "division": "Studio",
            "registry_slug": "coop-sounds"
        }
    ]

    for division in result["divisions"]:
        status = business_status_by_slug.get(
            division["registry_slug"], "UNKNOWN"
        )
        division["operational_status"] = status
        division["status_note"] = (
            "Inherited from registered parent; "
            "not independently monitored"
        )

'''
    + src[end:]
)

replace_once(
    "    return jsonify(result)",
    '''    result["settled_revenue_classification"] = (
        "SETTLED_STATUS_NOT_INDEPENDENTLY_RECEIPT_VERIFIED"
    )

    return jsonify(result)''',
    "financial classification"
)

compile(src, str(p), "exec")

backup = Path(
    "office_server.py.backup_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
)

shutil.copy2(p, backup)
p.write_text(src)

print("UPGRADE SUCCESSFUL")
print("Backup:", backup)
print("Syntax: VALID")
print("Databases: UNCHANGED")
print("Payout configuration: UNCHANGED")
