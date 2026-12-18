"""Composição dos providers a partir da configuração (troca de modelos sem tocar na lógica)."""

from __future__ import annotations

from dataclasses import dataclass

from app.config.settings import Settings
from app.infrastructure.db import Database
from app.languages.registry import LanguageRegistry
from app.providers.base import LLMProvider, STTProvider, TTSProvider, VADProvider
from app.providers.llm.ollama import OllamaProvider
from app.providers.stt.faster_whisper import FasterWhisperProvider
from app.providers.tts.piper import PiperProvider
from app.providers.vad.silero import EnergyVAD, SileroVAD


@dataclass
class Container:
    settings: Settings
    db: Database
    registry: LanguageRegistry
    llm: LLMProvider
    stt: STTProvider
    tts: TTSProvider
    vad: VADProvider


def _pick_vad() -> VADProvider:
    try:
        import faster_whisper.vad  # noqa: F401

        return SileroVAD()
    except ImportError:
        return EnergyVAD()


def build_container(settings: Settings) -> Container:
    return Container(
        settings=settings,
        db=Database(settings.resolved_database_url),
        registry=LanguageRegistry(),
        llm=OllamaProvider(settings.ollama_url, settings.llm_timeout_s, settings.llm_keep_alive),
        stt=FasterWhisperProvider(
            settings.stt_model, settings.stt_models_dir, settings.stt_device, settings.stt_compute_type
        ),
        tts=PiperProvider(settings.tts_voices_dir),
        vad=_pick_vad(),
    )
