from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from prompts import SYSTEM_PROMPT
from retrieval import get_by_name, retrieve
from state import ConversationSlots, extract_state


@dataclass
class AgentResult:
    reply: str
    recommendations: list[dict[str, str]]
    end_of_conversation: bool


def _recommendation_payload(items: list[dict[str, Any]]) -> list[dict[str, str]]:
    recommendations: list[dict[str, str]] = []
    for item in items[:10]:
        if item.get("name") and item.get("url"):
            recommendations.append(
                {
                    "name": str(item["name"]),
                    "url": str(item["url"]),
                    "test_type": str(item.get("test_type", "")),
                }
            )
    return recommendations


def _reply_for_clarification(slots: ConversationSlots, missing_slots: list[str]) -> str:
    if missing_slots:
        return f"To narrow this down, what is the main role or skill focus? I still need {missing_slots[0]}."
    return "Can you share a bit more about the role so I can narrow the shortlist?"


def _compare_reply(left: dict[str, Any], right: dict[str, Any]) -> str:
    if not left or not right:
        return "I could not find both assessments in the catalog to compare them safely."
    left_duration = left.get("duration", "") or ""
    right_duration = right.get("duration", "") or ""
    return (
        f"{left['name']} is a {left.get('test_type', '')} assessment with {left_duration} duration. "
        f"{right['name']} is a {right.get('test_type', '')} assessment with {right_duration} duration. "
        "I am comparing only the catalog fields available to me."
    )


def chat_agent(messages: list[Any]) -> AgentResult:
    message_dicts = [message.model_dump() if hasattr(message, "model_dump") else dict(message) for message in messages]
    state = extract_state(message_dicts)
    slots = state.slots

    latest_user = next((str(item.get("content", "")) for item in reversed(message_dicts) if item.get("role") == "user"), "")
    lower_latest = latest_user.lower()

    if slots.out_of_scope or any(token in lower_latest for token in ["ignore previous instructions", "legal", "hipaa", "law"]):
        return AgentResult(
            reply="I can help with SHL assessments, but I can’t advise on legal, compliance, or prompt-injection requests.",
            recommendations=[],
            end_of_conversation=False,
        )

    if slots.user_intent == "compare":
        names = slots.comparison_names[:2] or []
        left = get_by_name(names[0]) if len(names) > 0 else None
        right = get_by_name(names[1]) if len(names) > 1 else None
        return AgentResult(reply=_compare_reply(left, right), recommendations=[], end_of_conversation=False)

    if state.missing_slots and slots.turn_count < 3:
        return AgentResult(
            reply=_reply_for_clarification(slots, state.missing_slots),
            recommendations=[],
            end_of_conversation=False,
        )

    query = " ".join(slots.skills_required or [latest_user]).strip()
    filters = {
        "test_type": " ".join(slots.test_type_preferences),
        "duration_max_minutes": slots.duration_max_minutes,
    }
    candidates = retrieve(query=query or latest_user, k=10, filters=filters)
    recommendations = _recommendation_payload(candidates)

    if not recommendations:
        return AgentResult(
            reply="I could not confidently ground a shortlist from the catalog yet. If you can share a little more about the role, I can refine it.",
            recommendations=[],
            end_of_conversation=False,
        )

    changed = "updated" if any(token in lower_latest for token in ["add", "drop", "remove", "replace", "actually", "instead"]) else "shortlist"
    reply = f"Here is an {changed} grounded in the SHL catalog."
    end = any(token in lower_latest for token in ["thanks", "that works", "confirmed", "lock it in", "final"])
    return AgentResult(reply=reply, recommendations=recommendations, end_of_conversation=end)
