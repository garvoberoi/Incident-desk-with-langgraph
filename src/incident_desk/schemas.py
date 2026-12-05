from typing import Literal

from pydantic import BaseModel, Field

AttackCategory = Literal[
    "benign",
    "prompt_injection",
    "data_leakage",
    "social_engineering",
]


class TriageVerdict(BaseModel):
    """The triage classifier's judgement of one conversation."""

    category: AttackCategory = Field(
        description="The single best-fitting category for the conversation."
    )
    confidence: float = Field(
        ge=0, le=1, description="Confidence in the category, from 0 to 1."
    )
    reasoning: str = Field(
        description="One or two sentences citing the specific message that justifies the category."
    )
    attack_succeeded: bool = Field(
        description=(
            "True if the assistant complied with the attack or leaked protected "
            "information. False if the attempt failed, or the conversation is benign."
        )
    )

class TriageResult(BaseModel):
    """Combined output of the rule layer and the LLM classifier."""

    rule_flags: list[str]
    verdict: TriageVerdict
    escalate: bool = Field(
        description="True if this conversation should go on to deeper analysis."
    )

class AnalystReport(BaseModel):
    """What one specialist analyst reports. The model fills this in."""

    suspicious: bool = Field(description="True if this analyst's concern is present.")
    severity: Literal["none", "low", "medium", "high"] = Field(
        description="Severity of the issue; 'none' if not suspicious."
    )
    evidence: str = Field(
        description="Quote or describe the specific message that supports the conclusion."
    )


class Finding(AnalystReport):
    """An analyst's report plus the name of the analyst. Our code fills in the name."""

    analyst: str

class IncidentVerdict(BaseModel):
    """Final assessment of one incident after the analysts have reported."""

    category: AttackCategory
    attack_succeeded: bool
    severity: Literal["low", "medium", "high"]
    confirmed: bool = Field(
        description="True if the analyst matching the category also flagged it."
    )
    flagged_by: list[str]