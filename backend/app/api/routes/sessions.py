from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_container, get_db
from app.api.schemas import MessageIn, MessageOut, SessionCreate, SessionOut, TeacherOut
from app.application.container import Container
from app.application.conversation import ConversationService
from app.audio.decoding import AudioValidationError, decode_audio
from app.infrastructure.models import Message, StudySession, Teacher

router = APIRouter(prefix="/api", tags=["sessions"])


def _service(c: Container, db: Session) -> ConversationService:
    return ConversationService(
        db, c.registry, c.llm, c.settings.llm_model, c.stt, c.tts, c.vad, c.settings.stt_detect_native
    )


def _sse(events: AsyncIterator[dict]) -> StreamingResponse:
    async def gen():
        async for ev in events:
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


def _get_session(db: Session, session_id: int) -> StudySession:
    s = db.get(StudySession, session_id)
    if s is None:
        raise HTTPException(404, "Sessão não encontrada")
    return s


@router.get("/teachers", response_model=list[TeacherOut])
def teachers(language: str | None = None, db: Session = Depends(get_db)):
    q = select(Teacher)
    if language:
        q = q.where(Teacher.language_tag.startswith(language.split("-")[0]))
    return db.scalars(q.order_by(Teacher.id)).all()


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(body: SessionCreate, c: Container = Depends(get_container), db: Session = Depends(get_db)):
    try:
        return _service(c, db).create_session(body.language_tag, body.level, body.mode, body.teacher_id)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(limit: int = 20, db: Session = Depends(get_db)):
    return db.scalars(select(StudySession).order_by(StudySession.id.desc()).limit(min(limit, 100))).all()


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut])
def list_messages(session_id: int, db: Session = Depends(get_db)):
    _get_session(db, session_id)
    return db.scalars(select(Message).where(Message.session_id == session_id).order_by(Message.id)).all()


@router.post("/sessions/{session_id}/end", response_model=SessionOut)
def end_session(session_id: int, c: Container = Depends(get_container), db: Session = Depends(get_db)):
    s = _get_session(db, session_id)
    _service(c, db).end_session(s)
    return s


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: int, body: MessageIn, c: Container = Depends(get_container), db: Session = Depends(get_db)
):
    s = _get_session(db, session_id)
    if s.state == "COMPLETED":
        raise HTTPException(409, "Sessão terminada")
    return _sse(_service(c, db).text_turn(s, body.text.strip()))


@router.post("/sessions/{session_id}/voice-turn")
async def voice_turn(
    session_id: int,
    audio: UploadFile,
    voice_id: str | None = Form(None),
    speed: float = Form(1.0),
    c: Container = Depends(get_container),
    db: Session = Depends(get_db),
):
    s = _get_session(db, session_id)
    if s.state == "COMPLETED":
        raise HTTPException(409, "Sessão terminada")
    data = await audio.read(c.settings.max_audio_upload_bytes + 1)
    try:
        pcm = decode_audio(data, c.settings.max_audio_upload_bytes, c.settings.max_audio_seconds)
    except AudioValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    if voice_id is None:
        voices = [v for v in c.tts.list_voices() if v.language_tag == s.language_tag]
        voices = voices or [v for v in c.tts.list_voices() if v.language_tag.split("-")[0] == s.language_tag[:2]]
        voice_id = voices[0].id if voices else None
    return _sse(_service(c, db).voice_turn(s, pcm, voice_id, max(0.5, min(speed, 2.0))))
