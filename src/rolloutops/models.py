"""Shared typed objects used by the CLI, API, and storage layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Prompt audit severity levels."""

    NONE = "none"
    MINOR = "minor"
    MAJOR = "major"
    CRITICAL = "critical"


@dataclass(frozen=True)
class ModelScheduleEntry:
    """One model assignment for one prompt rollout."""

    prompt_index: int
    rollout_index: int
    model_name: str


@dataclass(frozen=True)
class PromptAuditHits:
    """Boolean signals used by prompt audit output."""

    real_dev_scenario: bool
    repo_grounded: bool
    actionable: bool
    natural_request_style: bool
    repo_related_qa_if_applicable: bool
    dind_risk: bool

    def as_dict(self) -> dict[str, bool]:
        return {
            "real_dev_scenario": self.real_dev_scenario,
            "repo_grounded": self.repo_grounded,
            "actionable": self.actionable,
            "natural_request_style": self.natural_request_style,
            "repo_related_qa_if_applicable": self.repo_related_qa_if_applicable,
            "dind_risk": self.dind_risk,
        }


@dataclass(frozen=True)
class PromptAuditResult:
    """Result compatible with the prompt auto-review JSON shape."""

    qualified: bool
    score: int
    summary: str
    reasons: list[str]
    hits: PromptAuditHits
    severity: Severity
    suggestions: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "qualified": self.qualified,
            "score": self.score,
            "summary": self.summary,
            "reasons": self.reasons,
            "hits": self.hits.as_dict(),
            "severity": self.severity.value,
            "suggestions": self.suggestions,
        }


@dataclass(frozen=True)
class ScoreAuditResult:
    """Human-readable score reason audit result."""

    reasonable: bool
    supportable_score: int | None
    evidence_sufficient: bool
    core_tasks: list[str]
    covered_tasks: list[str]
    missing_requirements: list[str]
    current_score_supported: bool
    evidence_gap: str | None
    conclusion: str

    def supportable_score_label(self) -> str:
        return "无法判断" if self.supportable_score is None else str(self.supportable_score)


@dataclass(frozen=True)
class RolloutRecord:
    """Stored rollout metadata."""

    rollout_id: str
    prompt_index: int
    rollout_index: int
    model_name: str
    session_id: str
    score: int
    score_reason: str
    patch_path: str
    notes: str = ""
