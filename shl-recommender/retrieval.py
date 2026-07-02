from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "data" / "catalog.json"


@dataclass
class Assessment:
    name: str
    url: str
    test_type: str
    description: str = ""
    job_levels: list[str] | None = None
    duration: str | None = None
    remote_testing: bool | None = None
    skills: list[str] | None = None
    languages: list[str] | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Assessment":
        return cls(
            name=str(data.get("name", "")),
            url=str(data.get("url", "")),
            test_type=str(data.get("test_type", "")),
            description=str(data.get("description", "")),
            job_levels=data.get("job_levels") or [],
            duration=data.get("duration"),
            remote_testing=data.get("remote_testing"),
            skills=data.get("skills") or [],
            languages=data.get("languages") or [],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "url": self.url,
            "test_type": self.test_type,
            "description": self.description,
            "job_levels": self.job_levels or [],
            "duration": self.duration,
            "remote_testing": self.remote_testing,
            "skills": self.skills or [],
            "languages": self.languages or [],
        }


def load_catalog() -> list[Assessment]:
    if not CATALOG_PATH.exists():
        return []
    raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return [Assessment.from_dict(item) for item in raw]


def _score(assessment: Assessment, query: str, filters: dict[str, Any] | None = None) -> float:
    text = " ".join(
        [
            assessment.name,
            assessment.description,
            " ".join(assessment.skills or []),
            " ".join(assessment.languages or []),
            assessment.test_type,
        ]
    ).lower()
    q = query.lower()
    score = 0.0
    for token in q.split():
        if token in text:
            score += 1.0
    if filters:
        wanted = str(filters.get("test_type", "")).lower()
        if wanted and wanted in assessment.test_type.lower():
            score += 2.0
        max_minutes = filters.get("duration_max_minutes")
        if max_minutes and assessment.duration:
            digits = "".join(ch for ch in assessment.duration if ch.isdigit())
            if digits and int(digits) <= int(max_minutes):
                score += 1.0
    return score


def retrieve(query: str, k: int = 10, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    catalog = load_catalog()
    scored = sorted(((assessment, _score(assessment, query, filters)) for assessment in catalog), key=lambda item: item[1], reverse=True)
    return [assessment.to_dict() for assessment, score in scored if score > 0][:k]


def get_by_name(name: str) -> dict[str, Any] | None:
    needle = name.strip().lower()
    for assessment in load_catalog():
        if assessment.name.lower() == needle:
            return assessment.to_dict()
    for assessment in load_catalog():
        if needle in assessment.name.lower():
            return assessment.to_dict()
    return None
