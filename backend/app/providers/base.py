"""Contratos abstratos dos providers de IA (requisito 5).

A lógica pedagógica e a interface dependem apenas destes contratos.
Cada provider declara as capacidades *reais* que tem, e o estado de
disponibilidade é verificado em tempo de execução (``health``), nunca assumido.
"""

from __future__ import annotations

import abc
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

import numpy as np


class ProviderStatus(StrEnum):
    AVAILABLE = "available"
    NOT_INSTALLED = "not_installed"  # dependência/modelo em falta
    UNREACHABLE = "unreachable"  # serviço local não responde (ex.: Ollama parado)
    ERROR = "error"


@dataclass(slots=True)
class ProviderHealth:
    status: ProviderStatus
    detail: str = ""
    models: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status is ProviderStatus.AVAILABLE


@dataclass(slots=True, frozen=True)
class Capabilities:
    """Capacidades declaradas. ``languages`` vazio significa "não declarado"; nunca "todos"."""

    streaming: bool = False
    languages: frozenset[str] = frozenset()
    structured_output: bool = False
    word_timestamps: bool = False
    language_detection: bool = False
    notes: str = ""

    def supports_language(self, tag: str) -> bool:
        base = tag.split("-")[0].lower()
        return tag in self.languages or base in self.languages


# ---------------------------------------------------------------- LLM


@dataclass(slots=True)
class ChatMessage:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(slots=True)
class GenerationOptions:
    temperature: float = 0.7
    max_tokens: int = 400
    json_schema: dict | None = None
    think: bool = False  # desativar raciocínio por defeito para baixar latência em conversação


@dataclass(slots=True)
class LLMChunk:
    text: str
    done: bool = False
    # métricas reportadas pelo runtime no último chunk (quando disponíveis)
    eval_count: int | None = None
    eval_duration_ns: int | None = None
    prompt_eval_duration_ns: int | None = None
    load_duration_ns: int | None = None


class LLMProvider(abc.ABC):
    name: str

    @abc.abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abc.abstractmethod
    async def health(self) -> ProviderHealth: ...

    @abc.abstractmethod
    def stream_chat(
        self, model: str, messages: list[ChatMessage], options: GenerationOptions | None = None
    ) -> AsyncIterator[LLMChunk]: ...

    async def chat(self, model: str, messages: list[ChatMessage], options: GenerationOptions | None = None) -> str:
        parts: list[str] = []
        async for chunk in self.stream_chat(model, messages, options):
            parts.append(chunk.text)
        return "".join(parts)


# ---------------------------------------------------------------- STT


@dataclass(slots=True)
class TranscriptSegment:
    start: float
    end: float
    text: str
    avg_logprob: float | None = None
    no_speech_prob: float | None = None


@dataclass(slots=True)
class Transcript:
    text: str
    language: str | None
    language_probability: float | None
    segments: list[TranscriptSegment]
    duration_s: float


class STTProvider(abc.ABC):
    name: str

    @abc.abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abc.abstractmethod
    async def health(self) -> ProviderHealth: ...

    @abc.abstractmethod
    async def transcribe(
        self,
        audio_16k_mono: np.ndarray,
        language: str | None = None,
        allowed_languages: tuple[str, ...] | None = None,
    ) -> Transcript:
        """``audio_16k_mono``: float32 em [-1, 1], 16 kHz, mono.

        ``language`` força o idioma. Sem ele, ``allowed_languages`` (o 1.º é o preferido) restringe a
        deteção: o aluno pode falar no idioma alvo ou na língua nativa, e forçar o alvo fazia o STT
        "traduzir" a fala em português.
        """


# ---------------------------------------------------------------- TTS


@dataclass(slots=True)
class Voice:
    id: str
    language_tag: str
    name: str
    quality: str = ""
    license: str = "desconhecida"


@dataclass(slots=True)
class SynthesizedAudio:
    pcm16: bytes
    sample_rate: int
    channels: int = 1


class TTSProvider(abc.ABC):
    name: str

    @abc.abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abc.abstractmethod
    async def health(self) -> ProviderHealth: ...

    @abc.abstractmethod
    def list_voices(self) -> list[Voice]: ...

    @abc.abstractmethod
    def stream_synthesize(self, text: str, voice_id: str, speed: float = 1.0) -> AsyncIterator[SynthesizedAudio]:
        """Produz áudio por frase/bloco, permitindo reprodução antes de toda a síntese terminar."""


# ---------------------------------------------------------------- VAD


@dataclass(slots=True)
class SpeechSpan:
    start_s: float
    end_s: float


class VADProvider(abc.ABC):
    name: str

    @abc.abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abc.abstractmethod
    async def health(self) -> ProviderHealth: ...

    @abc.abstractmethod
    def speech_spans(self, audio_16k_mono: np.ndarray) -> list[SpeechSpan]: ...
