import hashlib
import json
import sqlite3
import time
from typing import Any, Iterable, Optional


def now_ts() -> int:
    return int(time.time())


class CoopScout:
    def __init__(
        self,
        db_path: str,
        min_score: float = 0.60,
        min_reward_usd: float = 0.0,
        default_max_attempts: int = 3,
    ) -> None:
        self.db_path = db_path
        self.min_score = min_score
        self.min_reward_usd = min_reward_usd
        self.default_max_attempts = default_max_attempts

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def qualify(self, opportunity: dict[str, Any]) -> tuple[bool, float, str]:
        """
        Return (qualified, score, reason).
        Expects keys like: source, external_id, title, reward_usd (optional), fit_score (optional).
        """
        if not opportunity.get("source") or not opportunity.get("external_id"):
            return False, 0.0, "missing_source_or_external_id"

        reward = float(opportunity.get("reward_usd") or 0.0)
        if reward < self.min_reward_usd:
            return False, 0.0, f"reward_below_min:{reward:.2f}<{self.min_reward_usd:.2f}"

        raw_score = opportunity.get("fit_score")
        if raw_score is not None:
            score = max(0.0, min(1.0, float(raw_score)))
        else:
            title = str(opportunity.get("title") or "").strip()
            title_bonus = 0.35 if len(title) >= 8 else 0.10
            reward_bonus = min(0.55, reward / 20.0) if reward > 0 else 0.35
            score = round(min(1.0, title_bonus + reward_bonus), 4)

        if score < self.min_score:
            return False, score, f"score_below_min:{score:.2f}<{self.min_score:.2f}"

        return True, score, "qualified"

    @staticmethod
    def build_idempotency_key(task_type: str, source: str, external_id: str) -> str:
        raw = f"{task_type}:{source}:{external_id}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def enqueue_task(
        self,
        task_type: str,
        source: str,
        external_id: str,
        payload: dict[str, Any],
        target_key: Optional[str] = None,
        priority: int = 50,
        max_attempts: Optional[int] = None,
        run_after_offset_seconds: int = 0,
    ) -> dict[str, Any]:
        """Idempotently insert a task. Returns {'inserted': bool, 'idempotency_key': str}."""
        ts = now_ts()
        idem_key = self.build_idempotency_key(task_type, source, external_id)
        attempts_cap = max_attempts if max_attempts is not None else self.default_max_attempts
        run_after = ts + max(0, int(run_after_offset_seconds))
        payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)

        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO tasks (
                        idempotency_key, task_type, target_key, payload_json,
                        status, priority, attempt_count, max_attempts,
                        run_after, lease_expires_at, worker_id, last_error,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, 'queued', ?, 0, ?, ?, NULL, NULL, NULL, ?, ?)
                    """,
                    (
                        idem_key,
                        task_type,
                        target_key,
                        payload_json,
                        int(priority),
                        int(attempts_cap),
                        run_after,
                        ts,
                        ts,
                    ),
                )
                conn.execute("COMMIT;")
                return {
                    "inserted": cur.rowcount == 1,
                    "idempotency_key": idem_key,
                }
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def scan_and_enqueue(
        self,
        opportunities: Iterable[dict[str, Any]],
        task_type: str = "opportunity_execution",
        default_priority: int = 50,
    ) -> dict[str, int]:
        stats = {"scanned": 0, "qualified": 0, "enqueued": 0, "duplicates": 0, "rejected": 0}
        for opp in opportunities:
            stats["scanned"] += 1
            ok, score, _reason = self.qualify(opp)
            if not ok:
                stats["rejected"] += 1
                continue

            stats["qualified"] += 1
            enriched_payload = dict(opp)
            enriched_payload["qualification_score"] = score
            priority = int(opp.get("priority", default_priority))
            target_key = opp.get("target_key") or opp.get("source")

            res = self.enqueue_task(
                task_type=task_type,
                source=str(opp["source"]),
                external_id=str(opp["external_id"]),
                payload=enriched_payload,
                target_key=str(target_key) if target_key else None,
                priority=priority,
            )
            if res["inserted"]:
                stats["enqueued"] += 1
            else:
                stats["duplicates"] += 1
        return stats

def calculate_profit_score(
    est_payout: float = 0.0,
    est_cost: float = 0.0,
    base_score: float = 0.5,
) -> dict[str, float]:
    payout = float(est_payout or 0.0)
    cost = float(est_cost or 0.0)
    net = round(payout - cost, 4)
    margin_ratio = (net / payout) if payout > 0 else (0.0 if cost == 0 else -1.0)
    adjusted_score = round(
        min(1.0, max(0.0, float(base_score) + max(-0.4, min(0.4, net * 0.05)))),
        4,
    )
    priority = 80 if net >= 10.0 else (60 if net > 0 else 40)
    return {
        "est_payout": payout,
        "est_cost": cost,
        "est_net": net,
        "margin_ratio": round(margin_ratio, 4),
        "score": adjusted_score,
        "priority": float(priority),
    }


def score_opportunity(
    opportunity: dict[str, object],
    base_score: float = 0.5,
) -> dict[str, float]:
    est_payout = float(opportunity.get("est_payout", 0.0) or 0.0)
    est_cost = float(opportunity.get("est_cost", 0.0) or 0.0)
    return calculate_profit_score(
        est_payout=est_payout,
        est_cost=est_cost,
        base_score=base_score,
    )
