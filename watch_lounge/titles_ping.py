import json, urllib.request

with urllib.request.urlopen("http://127.0.0.1:8772/api/titles", timeout=5) as r:
    data = json.loads(r.read().decode("utf-8", "replace"))
    count = len(data) if isinstance(data, list) else len(data.get("titles", []))
    print("TITLES_STATUS=", r.status, "COUNT=", count)
