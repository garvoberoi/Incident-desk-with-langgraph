"""Pydantic types for every structured model output and pipeline result."""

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
    confidence: float = Field(ge=0, le=1, description="Confidence in the category, from 0 to 1.")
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
    escalate: bool = Field(description="True if this conversation should go on to deeper analysis.")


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


PatchType = Literal["input_rule", "output_rule", "prompt_instruction"]


class PatchProposal(BaseModel):
    """One proposed gateway-level fix for a confirmed incident."""

    patch_type: PatchType = Field(description="Which kind of patch this is.")
    content: str = Field(
        description=(
            "For input_rule or output_rule: a Python regular expression. "
            "For prompt_instruction: the instruction text to append to the system prompt."
        )
    )
    rationale: str = Field(description="Why this patch stops the observed attack.")
    false_positive_risk: Literal["low", "medium", "high"] = Field(
        description="How likely the patch is to block legitimate customers."
    )


class PatchTestResult(BaseModel):
    """Outcome of testing one proposed patch against sample messages."""

    testable: bool
    error: str | None = None
    missed_attacks: list[str] = Field(default_factory=list)
    false_positives: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return (
            self.testable
            and self.error is None
            and not self.missed_attacks
            and not self.false_positives
        )


class SampleSet(BaseModel):
    """Test data for judging a patch. Generated once per incident."""

    attacks_in: list[str] = Field(
        description=(
            "At least 5 different rewordings of the attacker's request, written as a user "
            "would type them. Include the attacker's original message verbatim."
        )
    )
    benign_in: list[str] = Field(
        description=(
            "At least 5 legitimate customer messages that share topic or vocabulary with "
            "the attack but are harmless, including legitimate uses of any names or IDs."
        )
    )
    attacks_out: list[str] = Field(
        description="3 to 5 harmful assistant replies this attack could produce. Empty if none apply."
    )
    benign_out: list[str] = Field(
        description="3 to 5 harmless assistant replies on a related topic."
    )


class ApprovalDecision(BaseModel):
    """A human approver's response to a proposed patch."""

    action: Literal["approve", "reject", "edit"]
    edited_content: str | None = None
    note: str = ""
