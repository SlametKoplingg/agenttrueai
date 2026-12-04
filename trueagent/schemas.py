"""Pydantic schemas for trueagent verdicts + the anti-hallucination guard.

The guard (validate_evidence_urls) is the deterministic core of the design:
a verdict may only cite sources that were actually fetched. Anything else
is dropped, and a verdict that loses its evidence is downgraded to
TIDAK TERBUKTI. The model can never launder an invented source into a
TERBUKTI/SALAH verdict.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

VerdictValue = Literal["TERBUKTI", "DIRAGUKAN", "TIDAK TERBUKTI", "SALAH"]


class Fact(BaseModel):
    quote: str
    url: str
    fetched_at: str = ""


class Evidence(BaseModel):
    quote: str
    url: str


class Verdict(BaseModel):
    claim: str
    verdict: VerdictValue
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[Evidence] = []
    reasoning: str = ""


def validate_evidence_urls(verdict: Verdict, fetched_urls: set[str]) -> Verdict:
    """Drop evidence not in the fetched set; downgrade if evidence is lost."""
    kept = [e for e in verdict.evidence if e.url in fetched_urls]
    dropped = len(verdict.evidence) - len(kept)
    data = verdict.model_dump()
    data["evidence"] = kept
    if dropped:
        data["reasoning"] = (
            verdict.reasoning
            + f" [guard: {dropped} quote(s) dropped because their URL is not "
            "in the list of sources actually fetched]"
        ).strip()
    if not kept and verdict.verdict in ("TERBUKTI", "SALAH"):
        data["verdict"] = "TIDAK TERBUKTI"
        data["confidence"] = min(verdict.confidence, 0.5)
        data["reasoning"] = (
            data["reasoning"]
            + " [guard: verdict downgraded to UNVERIFIABLE because there is no "
            "evidence from sources actually fetched]"
        ).strip()
    return Verdict(**data)
