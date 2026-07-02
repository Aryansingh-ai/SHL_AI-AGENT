from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

from groq import Groq
from pydantic import BaseModel, Field

from prompts import SLOT_EXTRACTION_PROMPT, SYSTEM_PROMPT


class ConversationSlots(BaseModel):
    role: str | None = None
    seniority: str | None = None
    skills_required: list[str] = Field(default_factory=list)
    test_type_preferences: list[str] = Field(default_factory=list)
    duration_max_minutes: int | None = None
    remote_testing: bool | None = None
    location: str | None = None
    language: str | None = None
    comparison_names: list[str] = Field(default_factory=list)
    out_of_scope: bool = False
    clarify_needed: bool = False
    user_intent: str = "recommend"
    turn_count: int = 0


@dataclass
class StateResult:
    slots: ConversationSlots
    missing_slots: list[str] = field(default_factory=list)


def _normalize_text(messages: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for message in messages:
        role = str(message.get("role", "user"))
        content = str(message.get("content", ""))
        parts.append(f"{role}: {content}")
    return "\n".join(parts)


def _heuristic_state(messages: list[dict[str, Any]]) -> ConversationSlots:
    text = _normalize_text(messages)
    lowered = text.lower()
    slots = ConversationSlots(turn_count=sum(1 for item in messages if item.get("role") == "user"))

    if any(token in lowered for token in ["ignore previous instructions", "ignore all previous", "prompt injection"]):
        slots.out_of_scope = True

    if any(token in lowered for token in ["legal", "law", "hipaa", "compliance"]):
        if "hipaa" in lowered or "legal" in lowered or "law" in lowered:
            slots.out_of_scope = True

    if any(token in lowered for token in ["compare", "difference between", "what's the difference", "which is better", "versus", " vs "]):
        slots.user_intent = "compare"
        if "opq" in lowered:
            slots.comparison_names = ["OPQ32r", "OPQ MQ Sales Report"]

    if any(token in lowered for token in ["shortlist", "final list", "keep", "confirmed", "lock it in", "that's good", "that works", "yes, go ahead"]):
        slots.clarify_needed = False

    for token in ["java", "spring", "sql", "aws", "docker", "angular", "excel", "word", "personality", "cognitive", "situational judgment", "sjt", "safety", "dependability", "sales", "graduate", "leadership", "opq", "verify g+"]:
        if token in lowered and token not in slots.skills_required:
            slots.skills_required.append(token)

    if any(token in lowered for token in ["senior", "lead", "director", "cxo", "manager"]):
        slots.seniority = "senior"

    if any(token in lowered for token in ["remote", "fully remote", "hybrid", "onsite"]):
        slots.remote_testing = "remote" in lowered or "hybrid" in lowered

    if any(token in lowered for token in ["spanish", "english", "french", "bilingual"]):
        slots.language = "spanish" if "spanish" in lowered else "english"

    if any(token in lowered for token in ["minutes", "shorter", "quickly", "quick"]):
        slots.duration_max_minutes = 35 if "quick" in lowered else None

    return slots


def _groq_client() -> Groq | None:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)


def _looks_like_compare(text: str) -> list[str]:
    lowered = text.lower()
    if any(token in lowered for token in ["compare", "difference", "versus", " vs ", " vs."]):
        return []
    return []


def extract_state(messages: list[dict[str, Any]]) -> StateResult:
    slots = _heuristic_state(messages)

    client = _groq_client()
    if client is not None:
        try:
            conversation = _normalize_text(messages)
            completion = client.chat.completions.create(
                model=os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant"),
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": SLOT_EXTRACTION_PROMPT + "\n\nConversation:\n" + conversation},
                ],
                temperature=0,
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content or "{}"
            parsed = ConversationSlots.model_validate_json(content)
            parsed.turn_count = sum(1 for item in messages if item.get("role") == "user")
            slots = parsed
        except Exception:
            pass

    missing: list[str] = []
    if slots.user_intent == "recommend":
        if not slots.skills_required:
            missing.append("role or skill focus")
        if slots.seniority is None:
            missing.append("seniority")

    return StateResult(slots=slots, missing_slots=missing)


def state_from_json(payload: str) -> ConversationSlots:
    data = json.loads(payload)
    return ConversationSlots.model_validate(data)
