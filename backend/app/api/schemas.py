from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

CEFR = Literal["A0", "A1", "A2", "B1", "B2", "C1", "C2"]


class SessionCreate(BaseModel):
    language_tag: str = Field(min_length=2, max_length=35, examples=["es-ES"])
    level: CEFR = "A1"
    mode: Literal["text", "voice_ptt", "voice_auto"] = "text"
    teacher_id: int | None = None


class SessionOut(BaseModel):
    id: int
    language_tag: str
    mode: str
    state: str
    llm_model: str | None
    started_at: datetime
    ended_at: datetime | None

    model_config = {"from_attributes": True}


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    original_transcript: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TeacherOut(BaseModel):
    id: int
    name: str
    language_tag: str
    personality: str
    style: str
    voice_id: str | None
    speech_rate: float

    model_config = {"from_attributes": True}
