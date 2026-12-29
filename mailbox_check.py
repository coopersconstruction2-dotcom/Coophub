import email
import imaplib
import os
from email.header import decode_header


def _decode_mime(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out: list[str] = []
    for raw, enc in parts:
        if isinstance(raw, bytes):
            out.append(raw.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(str(raw))
    return "".join(out).strip()


def check_mailbox(
    host: str | None = None,
    port: int = 993,
    username: str | None = None,
    password: str | None = None,
    mailbox: str = "INBOX",
    limit: int = 5,
) -> dict:
    imap_host = host or os.environ.get("COOP_IMAP_HOST", "")
    imap_port = int(os.environ.get("COOP_IMAP_PORT", str(port)))
    imap_user = username or os.environ.get("COOP_IMAP_USER", "")
    imap_pass = password or os.environ.get("COOP_IMAP_PASS", "")

    if not imap_host or not imap_user or not imap_pass:
        return {
            "ok": False,
            "error": "missing_imap_config",
            "required_env": ["COOP_IMAP_HOST", "COOP_IMAP_USER", "COOP_IMAP_PASS"],
            "messages": [],
        }

    try:
        conn = imaplib.IMAP4_SSL(imap_host, imap_port, timeout=15)
    except Exception as exc:
        return {
            "ok": False,
            "error": f"imap_connect_failed:{exc}",
            "messages": [],
        }

    try:
        try:
            conn.login(imap_user, imap_pass)
        except Exception as exc:
            return {
                "ok": False,
                "error": f"imap_login_failed:{exc}",
                "messages": [],
            }

        status, _ = conn.select(mailbox, readonly=True)
        if status != "OK":
            return {"ok": False, "error": f"select_failed:{mailbox}", "messages": []}

        typ, data = conn.search(None, "ALL")
        if typ != "OK" or not data or not data[0]:
            return {"ok": True, "mailbox": mailbox, "count": 0, "messages": []}

        ids = data[0].split()[-max(1, int(limit)):]
        items: list[dict] = []
        for msg_id in reversed(ids):
            f_typ, msg_data = conn.fetch(msg_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if f_typ != "OK" or not msg_data:
                continue
            raw_hdr = b""
            for part in msg_data:
                if isinstance(part, tuple) and len(part) > 1 and isinstance(part[1], (bytes, bytearray)):
                    raw_hdr = bytes(part[1])
                    break
            parsed = email.message_from_bytes(raw_hdr)
            items.append(
                {
                    "id": msg_id.decode("ascii", errors="replace"),
                    "from": _decode_mime(parsed.get("From")),
                    "subject": _decode_mime(parsed.get("Subject")),
                    "date": _decode_mime(parsed.get("Date")),
                    "requires_review_for_reply": True,
                }
            )

        return {
            "ok": True,
            "mailbox": mailbox,
            "count": len(items),
            "messages": items,
        }
    finally:
        try:
            conn.logout()
        except Exception:
            pass
