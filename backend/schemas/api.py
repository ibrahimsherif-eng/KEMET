from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.actions_gen import MuseumAction


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=2500)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    artifact_id: str = Field(min_length=1, max_length=150)
    artifact_name: str | None = Field(default=None, min_length=1, max_length=150)
    question: str = Field(min_length=1, max_length=1000)
    language: Literal["en", "ar"] = "en"
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)
    image_evidence: Literal["model_candidate", "visual_reference"] | None = None


class ChatResponse(BaseModel):
    answer_scope: str | None = None
    provider: str = "local"
    provider_status: str = "command"
    fallback_reason: str | None = None
    retry_after: int | None = None
    artifact_id: str | None = None
    answer: str
    grounded: bool
    citations: list[dict]
    actions: list[MuseumAction]
