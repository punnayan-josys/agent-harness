from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


FEATURE_STATUSES = {"failing", "passing", "blocked"}


@dataclass(frozen=True)
class Feature:
    id: str
    category: str
    description: str
    acceptance_criteria: list[str]
    verification: list[str]
    status: str = "failing"
    evidence: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "description": self.description,
            "acceptance_criteria": self.acceptance_criteria,
            "verification": self.verification,
            "status": self.status,
            "evidence": self.evidence,
        }


@dataclass(frozen=True)
class Check:
    id: str
    passed: bool
    message: str
    path: str | None = None

    def to_json(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "passed": self.passed,
            "message": self.message,
        }
        if self.path is not None:
            payload["path"] = self.path
        return payload


@dataclass(frozen=True)
class ValidationReport:
    target: Path
    checks: list[Check]

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)

    @property
    def score(self) -> float:
        if not self.checks:
            return 0.0
        passed_count = sum(1 for check in self.checks if check.passed)
        return passed_count / len(self.checks)

    def to_json(self) -> dict[str, Any]:
        return {
            "target": str(self.target),
            "passed": self.passed,
            "score": round(self.score, 4),
            "checks": [check.to_json() for check in self.checks],
        }
