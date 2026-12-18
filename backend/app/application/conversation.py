"""Serviço de conversação (texto e voz) — orquestra providers e persistência.

Produz eventos (dicts) consumidos pela API como Server-Sent Events.
As métricas de latência são medidas aqui com ``time.perf_counter`` e
persistidas em ``session_events`` (kind="latency").
"""

from __future__ import annotations

import base64
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.prompts import load_prompt
from app.audio.decoding import SR, pcm16_to_wav
from app.infrastructure.models import Message, SessionEvent, StudySession, Teacher
from app.languages.registry import LanguageRegistry
from app.providers.base import (
    ChatMessage,
    GenerationOptions,
    LLMProvider,
    STTProvider,
    TTSProvider,
    VADProvider,
)
from app.sessions.chunker import SentenceChunker
from app.sessions.state_machine import SessionState, SessionStateMachine

log = logging.getLogger(__name__)

HISTORY_TURNS = 12  # nunca enviar todo o histórico ao modelo (requisito 15.2)
# Margem à volta da fala detetada pelo VAD. Medido no PC (Whisper small, CPU int8): cortar rente
# aos limites degradou a transcrição (es_hola.wav: "soy de Portugal" -> "soy lepotunial"); com 1,0 s
# fica igual ao áudio completo. Cortar não poupa tempo (~1 s de STT para 3-6 s de áudio).
VAD_PAD_S = 1.0
NATIVE_LANGUAGE_TAG = "pt-PT"
NATIVE_LANGUAGE_NAME = "Português europeu (pt-PT)"
CONVERSATION_PROMPT_VERSION = 2


def native_language_note(target_language: str, native_language: str = NATIVE_LANGUAGE_NAME) -> str:
    """Nota de sistema para o turno em que o aluno falou na língua nativa em vez do idioma alvo."""
    return (
        f"The student's last message was spoken in {native_language}, not in {target_language}. "
        f"Do not answer as if they had said it in {target_language}. First give the natural way to say "
        f"their sentence in {target_language} (one short sentence), ask them to repeat it, then continue."
    )


def trim_to_speech(audio: np.ndarray, spans, pad_s: float = VAD_PAD_S) -> np.ndarray:
    """Recorta o silêncio antes/depois da fala, mantendo ``pad_s`` de margem de cada lado."""
    start = max(0, int((spans[0].start_s - pad_s) * SR))
    end = min(len(audio), int((spans[-1].end_s + pad_s) * SR))
    return audio[start:end]


@dataclass
class TurnMetrics:
    """Latências de um turno, em milissegundos. ``None`` = não medido neste turno."""

    mode: str
    audio_duration_ms: float | None = None
    vad_ms: float | None = None
    stt_ms: float | None = None
    llm_ttft_ms: float | None = None
    llm_total_ms: float | None = None
    llm_tokens: int | None = None
    llm_tokens_per_s: float | None = None
    llm_load_ms: float | None = None
    tts_first_chunk_ms: float | None = None
    time_to_first_audio_ms: float | None = None
    total_ms: float | None = None
    llm_model: str | None = None
    stt_language: str | None = None
    notes: list[str] = field(default_factory=list)


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 1)


class ConversationService:
    def __init__(
        self,
        db: Session,
        registry: LanguageRegistry,
        llm: LLMProvider,
        llm_model: str,
        stt: STTProvider | None = None,
        tts: TTSProvider | None = None,
        vad: VADProvider | None = None,
        detect_native: bool = True,
    ):
        self.db = db
        self.registry = registry
        self.llm = llm
        self.llm_model = llm_model
        self.stt = stt
        self.tts = tts
        self.vad = vad
        self.detect_native = detect_native

    # ------------------------------------------------------------ sessões

    def create_session(self, language_tag: str, level: str, mode: str, teacher_id: int | None) -> StudySession:
        if not self.registry.is_known_tag(language_tag):
            raise ValueError(f"Idioma/variante desconhecido: {language_tag}")
        s = StudySession(
            language_tag=language_tag,
            mode=mode,
            teacher_id=teacher_id,
            llm_model=self.llm_model,
            state=SessionState.LISTENING.value,
        )
        self.db.add(s)
        self.db.flush()
        self._event(s, "state_change", {"from": "IDLE", "to": "INITIALIZING"})
        self._event(s, "state_change", {"from": "INITIALIZING", "to": "LISTENING"})
        self._event(s, "config", {"level": level})
        self.db.commit()
        return s

    def end_session(self, s: StudySession) -> None:
        s.state = SessionState.COMPLETED.value
        s.ended_at = datetime.now(UTC)
        self._event(s, "state_change", {"to": "COMPLETED"})
        self.db.commit()

    def _event(self, s: StudySession, kind: str, payload: dict) -> None:
        self.db.add(SessionEvent(session_id=s.id, kind=kind, payload=payload))

    def _level(self, s: StudySession) -> str:
        ev = self.db.scalars(
            select(SessionEvent).where(SessionEvent.session_id == s.id, SessionEvent.kind == "config")
        ).first()
        return (ev.payload or {}).get("level", "A1") if ev else "A1"

    def _system_prompt(self, s: StudySession) -> str:
        info = self.registry.get(s.language_tag)
        variant = next((v["name_pt"] for v in info.variants if v["tag"] == s.language_tag), s.language_tag)
        teacher = self.db.get(Teacher, s.teacher_id) if s.teacher_id else None
        return load_prompt("conversation", CONVERSATION_PROMPT_VERSION).render(
            teacher_name=teacher.name if teacher else "Professor",
            target_language=info.endonym,
            target_variant=variant,
            level=self._level(s),
            native_language=NATIVE_LANGUAGE_NAME,
            teacher_style=(teacher.style if teacher else "paciente, encorajador, frases curtas"),
            mode="voice" if s.mode.startswith("voice") else "text",
        )

    def _context(self, s: StudySession, turn_note: str | None = None) -> list[ChatMessage]:
        msgs = self.db.scalars(
            select(Message).where(Message.session_id == s.id).order_by(Message.id.desc()).limit(HISTORY_TURNS * 2)
        ).all()
        history = [ChatMessage(m.role, m.content) for m in reversed(msgs) if m.role in ("user", "assistant")]
        note = [ChatMessage("system", turn_note)] if turn_note else []
        return [ChatMessage("system", self._system_prompt(s)), *history, *note]

    # ------------------------------------------------------------ turnos

    async def text_turn(self, s: StudySession, text: str) -> AsyncIterator[dict]:
        metrics = TurnMetrics(mode="text", llm_model=self.llm_model)
        t0 = time.perf_counter()
        self.db.add(Message(session_id=s.id, role="user", content=text))
        self.db.commit()
        async for ev in self._reply(s, metrics, t0, speak=False):
            yield ev

    async def voice_turn(
        self, s: StudySession, audio: np.ndarray, voice_id: str | None, speed: float = 1.0
    ) -> AsyncIterator[dict]:
        """Turno de voz completo: VAD -> STT -> LLM (streaming) -> TTS por frase."""
        sm = SessionStateMachine()
        sm.to(SessionState.INITIALIZING)
        sm.to(SessionState.LISTENING)
        metrics = TurnMetrics(
            mode="voice", llm_model=self.llm_model, audio_duration_ms=round(len(audio) / SR * 1000, 1)
        )
        t0 = time.perf_counter()  # ~ fim da fala do utilizador (push-to-talk largado / VAD do cliente)

        if self.stt is None:
            yield {"type": "error", "message": "STT não configurado"}
            return

        if self.vad is not None:
            tv = time.perf_counter()
            spans = self.vad.speech_spans(audio)
            metrics.vad_ms = _ms(tv)
            if not spans:
                yield {"type": "no_speech", "message": "Não foi detetada fala no áudio."}
                return
            audio = trim_to_speech(audio, spans)

        sm.to(SessionState.TRANSCRIBING)
        yield {"type": "state", "state": sm.state.value}
        ts = time.perf_counter()
        target = s.language_tag.split("-")[0].lower()
        native = NATIVE_LANGUAGE_TAG.split("-")[0].lower()
        # Não forçar o idioma alvo: o Whisper "traduzia" a fala em português para o idioma da sessão.
        if self.detect_native:
            transcript = await self.stt.transcribe(audio, allowed_languages=(target, native))
        else:
            transcript = await self.stt.transcribe(audio, language=s.language_tag)
        metrics.stt_ms = _ms(ts)
        metrics.stt_language = transcript.language
        if not transcript.text:
            yield {"type": "no_speech", "message": "A transcrição ficou vazia."}
            return
        turn_note = None
        if transcript.language and transcript.language != target:
            metrics.notes.append(f"STT detetou '{transcript.language}' numa sessão {s.language_tag}")
            if transcript.language == native:
                turn_note = native_language_note(self.registry.get(s.language_tag).endonym)
        yield {
            "type": "transcript",
            "text": transcript.text,
            "language": transcript.language,
            "language_probability": transcript.language_probability,
        }
        self.db.add(
            Message(session_id=s.id, role="user", content=transcript.text, original_transcript=transcript.text)
        )
        self.db.commit()
        sm.to(SessionState.THINKING)
        async for ev in self._reply(
            s, metrics, t0, speak=True, voice_id=voice_id, speed=speed, sm=sm, turn_note=turn_note
        ):
            yield ev

    async def _reply(
        self,
        s: StudySession,
        metrics: TurnMetrics,
        t0: float,
        speak: bool,
        voice_id: str | None = None,
        speed: float = 1.0,
        sm: SessionStateMachine | None = None,
        turn_note: str | None = None,
    ) -> AsyncIterator[dict]:
        yield {"type": "state", "state": SessionState.THINKING.value}
        chunker = SentenceChunker()
        parts: list[str] = []
        seq = 0
        tl = time.perf_counter()
        first_token = True
        can_speak = speak and self.tts is not None and voice_id is not None
        if speak and not can_speak:
            metrics.notes.append("TTS indisponível ou sem voz para este idioma: resposta só em texto")

        async def synth(sentence: str) -> AsyncIterator[dict]:
            nonlocal seq
            tt = time.perf_counter()
            async for audio in self.tts.stream_synthesize(sentence, voice_id, speed):
                if metrics.tts_first_chunk_ms is None:
                    metrics.tts_first_chunk_ms = _ms(tt)
                    metrics.time_to_first_audio_ms = _ms(t0)
                    if sm and sm.can(SessionState.ASSISTANT_SPEAKING):
                        sm.to(SessionState.ASSISTANT_SPEAKING)
                    yield {"type": "state", "state": SessionState.ASSISTANT_SPEAKING.value}
                wav = pcm16_to_wav(audio.pcm16, audio.sample_rate, audio.channels)
                yield {
                    "type": "audio",
                    "seq": seq,
                    "text": sentence,
                    "wav_b64": base64.b64encode(wav).decode("ascii"),
                }
                seq += 1

        try:
            async for chunk in self.llm.stream_chat(
                self.llm_model, self._context(s, turn_note), GenerationOptions(max_tokens=300)
            ):
                if chunk.text:
                    if first_token:
                        metrics.llm_ttft_ms = _ms(tl)
                        first_token = False
                    parts.append(chunk.text)
                    yield {"type": "token", "text": chunk.text}
                    if can_speak:
                        for sentence in chunker.feed(chunk.text):
                            async for ev in synth(sentence):
                                yield ev
                if chunk.done:
                    metrics.llm_tokens = chunk.eval_count
                    if chunk.eval_count and chunk.eval_duration_ns:
                        metrics.llm_tokens_per_s = round(chunk.eval_count / (chunk.eval_duration_ns / 1e9), 2)
                    if chunk.load_duration_ns:
                        metrics.llm_load_ms = round(chunk.load_duration_ns / 1e6, 1)
            metrics.llm_total_ms = _ms(tl)
            if can_speak:
                rest = chunker.flush()
                if rest:
                    async for ev in synth(rest):
                        yield ev
        except Exception as exc:  # erro de runtime local: reportar, não esconder
            log.warning("Falha no turno: %s", type(exc).__name__)
            self._event(s, "error", {"error": type(exc).__name__, "message": str(exc)[:300]})
            self.db.commit()
            yield {"type": "error", "message": str(exc)[:300]}
            return

        reply = "".join(parts).strip()
        msg = Message(session_id=s.id, role="assistant", content=reply)
        self.db.add(msg)
        metrics.total_ms = _ms(t0)
        self._event(s, "latency", asdict(metrics))
        self.db.commit()
        yield {"type": "metrics", "metrics": asdict(metrics)}
        yield {"type": "done", "message_id": msg.id, "text": reply}
