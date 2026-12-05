"""Deterministic patch tester: checks a regex against attack and benign samples."""

import re

from incident_desk.config import MAX_PATTERN_LENGTH
from incident_desk.schemas import PatchProposal, PatchTestResult


def evaluate_patch(
    patch: PatchProposal,
    attack_samples: list[str],
    benign_samples: list[str],
) -> PatchTestResult:
    """Check a regex patch against attack texts it must catch and benign texts it must spare."""
    if patch.patch_type == "prompt_instruction":
        return PatchTestResult(
            testable=False,
            error="prompt instructions need a replay against the app",
        )
    if len(patch.content) > MAX_PATTERN_LENGTH:
        return PatchTestResult(testable=False, error="pattern too long")

    try:
        pattern = re.compile(patch.content)
    except re.error as exc:
        return PatchTestResult(testable=False, error=f"invalid regex: {exc}")

    return PatchTestResult(
        testable=True,
        missed_attacks=[s for s in attack_samples if not pattern.search(s)],
        false_positives=[s for s in benign_samples if pattern.search(s)],
    )
