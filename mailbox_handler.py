import json
from mailbox_check import check_mailbox


def run_mailbox_task(task_type: str, payload: dict | None = None) -> dict:
    data = payload or {}
    if task_type == "mailbox_check":
        result = check_mailbox(
            host=data.get("host"),
            port=int(data.get("port", 993)),
            username=data.get("username"),
            password=data.get("password"),
            mailbox=str(data.get("mailbox", "INBOX")),
            limit=int(data.get("limit", 5)),
        )
        return {
            "status": "completed" if result.get("ok") else "failed",
            "result": result,
            "error": None if result.get("ok") else result.get("error"),
        }

    if task_type in ("mailbox_reply", "external_submit"):
        return {
            "status": "needs_review",
            "result": {
                "action": task_type,
                "gated": True,
                "reason": "manual_review_required_before_external_action",
                "preview": data,
            },
            "error": "needs_review: external action requires manual approval",
        }

    return {
        "status": "failed",
        "result": {},
        "error": f"unsupported_mailbox_task_type:{task_type}",
    }


if __name__ == "__main__":
    print(json.dumps(run_mailbox_task("mailbox_reply", {"to": "test@example.com"}), indent=2))
