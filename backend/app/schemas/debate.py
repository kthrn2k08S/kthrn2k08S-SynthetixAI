"""Strict Pydantic schemas for multi-round courtroom debate transcripts and Judge interventions."""

from typing import Literal

from pydantic import Field

from app.schemas.common import CamelModel

DebateSpeakerRole = Literal["PROPONENT", "OPPONENT", "JUDGE"]
DebateReplyTarget = Literal["PROPONENT", "OPPONENT", "JUDGE", "BOTH"]
DebateRoundKind = Literal["OPENING", "INTERVENTION", "REBUTTAL", "RULING", "CLOSING"]


class DebateTurn(CamelModel):
    """Single sequential turn inside the multi-round courtroom debate transcript."""

    turn_id: str = Field(min_length=1, max_length=64)
    round_number: int = Field(ge=1, le=3)
    round_kind: DebateRoundKind
    round_label: str = Field(min_length=1, max_length=80)
    speaker: DebateSpeakerRole
    replying_to: DebateReplyTarget | None = None
    headline: str = Field(min_length=10, max_length=1000)
    summary: str = Field(min_length=10, max_length=1500)
    points: list[str] = Field(default_factory=list)
    cited_evidence_ids: list[str] = Field(default_factory=list)
    has_new_evidence: bool | None = None


class JudgeInterventionDraft(CamelModel):
    """Judge bench question(s) targeting the core unresolved conflict after Round 1."""

    role: Literal["JUDGE"] = "JUDGE"
    biggest_disagreement: str = Field(min_length=15, max_length=600)
    questions: list[str] = Field(min_length=1, max_length=3)
    directed_to: Literal["PROPONENT", "OPPONENT", "BOTH"] = "BOTH"


class JudgeRoundCheckDraft(CamelModel):
    """Judge gate after Round 2 deciding whether Round 3 closings are warranted."""

    role: Literal["JUDGE"] = "JUDGE"
    has_new_evidence: bool
    rationale: str = Field(min_length=10, max_length=500)
