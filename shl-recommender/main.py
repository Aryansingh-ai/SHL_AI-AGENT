from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agent import AgentResult, chat_agent


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    role: str
    content: str = Field(default="")

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        if value not in {"user", "assistant"}:
            return "user"
        return value


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    reply: str
    recommendations: list[Recommendation]
    end_of_conversation: bool


app = FastAPI(title="SHL Conversational Assessment Recommender")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> JSONResponse:
    try:
        result: AgentResult = chat_agent(request.messages)
        payload = ChatResponse(
            reply=result.reply,
            recommendations=[Recommendation(**item) for item in result.recommendations],
            end_of_conversation=result.end_of_conversation,
        )
        return JSONResponse(content=payload.model_dump())
    except Exception as exc:  # pragma: no cover - safe fallback path
        logger.exception("chat failed: %s", exc)
        fallback = ChatResponse(
            reply="Sorry, I ran into an internal error while handling that request. Please try again.",
            recommendations=[],
            end_of_conversation=False,
        )
        return JSONResponse(content=fallback.model_dump())
