#!/data/data/com.termux/files/usr/bin/sh
PAYLOAD="$1"

ACTION_TYPE=$(python3 -c '
import json, sys
try:
    d = json.loads(sys.argv[1])
    print(d.get("type", ""))
except Exception:
    print("")
' "$PAYLOAD")

if [ "$ACTION_TYPE" = "open_app" ]; then
    URL=$(python3 -c '
import json, sys
try:
    d = json.loads(sys.argv[1])
    print(d.get("url") or d.get("value") or "")
except Exception:
    print("")
' "$PAYLOAD")

    PKG=$(python3 -c '
import json, sys
try:
    d = json.loads(sys.argv[1])
    print(d.get("package") or "")
except Exception:
    print("")
' "$PAYLOAD")

    if [ -n "$URL" ] && command -v termux-open-url >/dev/null 2>&1; then
        termux-open-url "$URL"
        exit $?
    fi

    if command -v adb >/dev/null 2>&1 && [ -n "$PKG" ]; then
        adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1
        exit $?
    fi

    echo "open_app unavailable: no URL/termux-open-url and no connected adb device" >&2
    exit 1
fi

echo "Action '$ACTION_TYPE' requires UI/adb or an Accessibility/Tasker/Automate hook" >&2
exit 1
