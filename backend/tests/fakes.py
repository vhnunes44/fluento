"""Test doubles. NÃO são prova de funcionamento dos modelos reais (requisito 27.7).

Servem apenas para testar orquestração, persistência e contratos de forma determinística.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import numpy as np

from app.providers.base import (
    Capabilities,
    ChatMessage,
    GenerationOptions,
    LLMChunk,
    LLMProvider,
    ProviderHealth,
    ProviderStatus,
    STTProvider,
    SynthesizedAudio,
    Transcript,
    TranscriptSegment,
    TTSProvider,
    Voice,
)


class FakeLLM(LLMProvider):
    name = "fake-llm"

    def __init__(self, reply: str = "¡Hola! Encantada. ¿De dónde eres?", fail: bool = False):
        self.reply = reply
        self.fail = fail
        self.calls: list[list[ChatMessage]] = []

    def capabilities(self) -> Capabilities:
        return Capabilities(streaming=True)

    async def health(self) -> ProviderHealth:
        return ProviderHealth(ProviderStatus.AVAILABLE, "fake", ["fake:1b"])

    async def list_models(self) -> list[dict]:
        return [{"name": "fake:1b"}]

    async def stream_chat(
        self, model: str, messages: list[ChatMessage], options: GenerationOptions | None = None
    ) -> AsyncIterator[LLMChunk]:
        self.calls.append(messages)
        if self.fail:
            raise RuntimeError("runtime local indisponível")
        for word in self.reply.split(" "):
            yield LLMChunk(text=word + " ")
        yield LLMChunk(text="", done=True, eval_count=10, eval_duration_ns=500_000_000)


class FakeSTT(STTProvider):
    name = "fake-stt"

    def __init__(self, text: str = "Hola, me llamo Vitor.", language: str = "es"):
        self.text = text
        self.language = language
        self.received: list[np.ndarray] = []
        self.calls: list[dict] = []

    def capabilities(self) -> Capabilities:
        return Capabilities(languages=frozenset({"es", "en"}))

    async def health(self) -> ProviderHealth:
        return ProviderHealth(ProviderStatus.AVAILABLE, "fake")

    async def transcribe(
        self,
        audio_16k_mono: np.ndarray,
        language: str | None = None,
        allowed_languages: tuple[str, ...] | None = None,
    ) -> Transcript:
        self.received.append(audio_16k_mono)
        self.calls.append({"language": language, "allowed_languages": allowed_languages})
        return Transcript(
            self.text,
            self.language,
            0.99,
            [TranscriptSegment(0, len(audio_16k_mono) / 16000, self.text)],
            len(audio_16k_mono) / 16000,
        )


class FakeTTS(TTSProvider):
    name = "fake-tts"

    def capabilities(self) -> Capabilities:
        return Capabilities(streaming=True, languages=frozenset({"es"}))

    async def health(self) -> ProviderHealth:
        return ProviderHealth(ProviderStatus.AVAILABLE, "fake", ["es_ES-fake-medium"])

    def list_voices(self) -> list[Voice]:
        return [Voice("es_ES-fake-medium", "es-ES", "fake")]

    async def stream_synthesize(
        self, text: str, voice_id: str, speed: float = 1.0
    ) -> AsyncIterator[SynthesizedAudio]:
        yield SynthesizedAudio(b"\x00\x00" * 2205, 22050)
