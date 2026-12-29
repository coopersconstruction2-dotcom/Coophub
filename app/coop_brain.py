"""Optional local evidence-to-experiment reasoning helpers for Coop.

This module is deliberately standalone: no network, API keys, database writes,
or external actions. It structures reasoning; it does not establish truth.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Iterable

class SourceType(str, Enum):
    DOCUMENT = "document"
    MESSAGE = "message"
    OBSERVATION = "observation"
    INFERENCE = "inference"
    ASSUMPTION = "assumption"

@dataclass(frozen=True)
class Evidence:
    statement: str
    source_type: SourceType
    source: str = ""
    confidence: float = 0.5
    supports: tuple[str, ...] = ()
    contradicts: tuple[str, ...] = ()
    def __post_init__(self):
        if not self.statement.strip(): raise ValueError("statement must not be empty")
        if not 0.0 <= self.confidence <= 1.0: raise ValueError("confidence must be between 0 and 1")

@dataclass
class Hypothesis:
    claim: str
    evidence_for: list[str] = field(default_factory=list)
    evidence_against: list[str] = field(default_factory=list)
    uncertainty: float = 0.5
    falsifier: str = ""
    next_test: str = ""
    predictions: list[dict[str, Any]] = field(default_factory=list)
    def __post_init__(self):
        if not self.claim.strip(): raise ValueError("claim must not be empty")
        self.uncertainty = min(1.0, max(0.0, float(self.uncertainty)))

class CoopBrain:
    """Small, transparent helpers for evidence tracking and test selection."""
    def __init__(self):
        self.evidence: list[Evidence] = []
        self.hypotheses: list[Hypothesis] = []
        self.lessons: list[dict[str, Any]] = []

    def ground(self, statement: str, source_type: str, source: str = "", confidence: float = 0.5,
               supports: Iterable[str] = (), contradicts: Iterable[str] = ()) -> Evidence:
        item = Evidence(statement, SourceType(source_type), source, float(confidence), tuple(supports), tuple(contradicts))
        self.evidence.append(item)
        return item

    def branch(self, *claims: str) -> list[Hypothesis]:
        created = [Hypothesis(c) for c in claims if c.strip()]
        self.hypotheses.extend(created)
        return created

    def connect(self, evidence: Evidence, hypothesis: Hypothesis, relation: str = "possible_lead") -> dict[str, str]:
        """Connect clues without upgrading a possible association into proof."""
        if evidence not in self.evidence: self.evidence.append(evidence)
        if hypothesis not in self.hypotheses: self.hypotheses.append(hypothesis)
        return {"evidence": evidence.statement, "hypothesis": hypothesis.claim,
                "relation": relation, "status": "lead_not_proof"}

    def challenge(self, hypothesis: Hypothesis, disconfirming_evidence: str) -> Hypothesis:
        text = disconfirming_evidence.strip()
        if not text: raise ValueError("disconfirming evidence must not be empty")
        hypothesis.evidence_against.append(text)
        hypothesis.uncertainty = min(1.0, hypothesis.uncertainty + 0.15)
        return hypothesis

    def discriminate(self, candidate_tests: Iterable[dict[str, Any]]) -> dict[str, Any] | None:
        """Choose the safest high-information test; ties preserve input order.

        Each candidate may include information_gain (0..1), cost (0..1),
        risk (0..1), and reversible (bool). Non-reversible tests are excluded.
        """
        scored = []
        for index, test in enumerate(candidate_tests):
            if not test.get("reversible", True): continue
            gain = _unit(test.get("information_gain", 0.5))
            cost = _unit(test.get("cost", 0.0))
            risk = _unit(test.get("risk", 0.0))
            score = gain - 0.25 * cost - 0.5 * risk
            scored.append((score, -index, dict(test, score=round(score, 4))))
        return max(scored, default=(None, None, None), key=lambda x: (x[0], x[1]))[2]

    def calibrate(self, hypothesis: Hypothesis) -> dict[str, Any]:
        supporting = len(hypothesis.evidence_for)
        opposing = len(hypothesis.evidence_against)
        # Evidence counts are only a transparent heuristic, not probabilities.
        adjusted = min(1.0, max(0.0, hypothesis.uncertainty + 0.1 * opposing - 0.05 * supporting))
        return {"claim": hypothesis.claim, "support_count": supporting,
                "conflict_count": opposing, "uncertainty_heuristic": round(adjusted, 3),
                "falsifier": hypothesis.falsifier or "Not specified",
                "next_test": hypothesis.next_test or "Not specified",
                "warning": "Heuristic only; not a calibrated probability."}

    def learn(self, hypothesis: Hypothesis, prediction: str, outcome: str) -> dict[str, Any]:
        if not prediction.strip() or not outcome.strip(): raise ValueError("prediction and outcome are required")
        lesson = {"claim": hypothesis.claim, "prediction": prediction.strip(), "outcome": outcome.strip(),
                  "matched": prediction.strip().casefold() == outcome.strip().casefold()}
        hypothesis.predictions.append(lesson)
        self.lessons.append(lesson)
        return lesson

    def prioritize(self, ambiguity: float, stakes: float, reversibility: float = 1.0) -> float:
        """Return a 0..1 review priority; high stakes and ambiguity rank higher."""
        return round(_unit(ambiguity) * _unit(stakes) * (1.0 - 0.5 * _unit(reversibility)), 4)

    def export(self) -> dict[str, Any]:
        return {"evidence": [{**asdict(e), "source_type": e.source_type.value} for e in self.evidence],
                "hypotheses": [asdict(h) for h in self.hypotheses], "lessons": list(self.lessons),
                "notice": "Structured reasoning aid, not proof or a guarantee of correctness."}

def _unit(value: Any) -> float:
    try: number = float(value)
    except (TypeError, ValueError): number = 0.0
    return min(1.0, max(0.0, number))
