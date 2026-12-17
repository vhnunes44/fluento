"""TTS local com Piper (piper-tts, GPL-3.0; cada voz tem licença própria).

Vozes em ``models/piper/<voz>.onnx`` + ``.onnx.json``. Download explícito via
``scripts/download_models.py``; aqui nunca se descarrega nada.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
from collections.abc import AsyncIterator
from pathlib import Path

from app.providers.base import (
    Capabilities,
    ProviderHealth,
    ProviderStatus,
    SynthesizedAudio,
    TTSProvider,
    Voice,
)

log = logging.getLogger(__name__)

_SENTENCE_RE = re.compile(r"(?<=[.!?¡¿…])\s+")


def split_sentences(text: str) -> list[str]:
    """Divide em frases para síntese incremental (primeiro áudio mais cedo)."""
    parts = [p.strip() for p in _SENTENCE_RE.split(text.strip()) if p.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def _import_piper():
    try:
        from piper_tts import PiperVoice, SynthesisConfig  # piper-tts >= 1.9
    except ImportError:  # pragma: no cover - versões antigas
        from piper import PiperVoice, SynthesisConfig
    return PiperVoice, SynthesisConfig


class PiperProvider(TTSProvider):
    name = "piper"

    def __init__(self, voices_dir: Path):
        self.voices_dir = Path(voices_dir)
        self._loaded: dict[str, object] = {}
        self._lock = threading.Lock()

    def list_voices(self) -> list[Voice]:
        voices: list[Voice] = []
        if not self.voices_dir.exists():
            return voices
        for cfg in sorted(self.voices_dir.glob("*.onnx.json")):
            onnx = cfg.with_suffix("")  # remove .json
            if not onnx.exists():
                continue
            vid = onnx.stem  # ex.: es_ES-davefx-medium
            try:
                meta = json.loads(cfg.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            lang = (meta.get("language") or {}).get("code") or vid.split("-")[0]
            voices.append(
                Voice(
                    id=vid,
                    language_tag=lang.replace("_", "-"),
                    name=vid.split("-")[1] if "-" in vid else vid,
                    quality=(meta.get("audio") or {}).get("quality", ""),
                    license="ver MODEL_CARD da voz (models/piper)",
                )
            )
        return voices

    def capabilities(self) -> Capabilities:
        langs = {v.language_tag for v in self.list_voices()}
        langs |= {t.split("-")[0].lower() for t in langs}
        return Capabilities(streaming=True, languages=frozenset(langs), notes="Streaming por frase.")

    async def health(self) -> ProviderHealth:
        try:
            _import_piper()
        except ImportError:
            return ProviderHealth(ProviderStatus.NOT_INSTALLED, "Pacote piper-tts não instalado (setup -Voice)")
        voices = self.list_voices()
        if not voices:
            return ProviderHealth(ProviderStatus.NOT_INSTALLED, f"Nenhuma voz Piper em {self.voices_dir}")
        return ProviderHealth(ProviderStatus.AVAILABLE, f"{len(voices)} voz(es) Piper", [v.id for v in voices])

    def _voice(self, voice_id: str):
        if not re.fullmatch(r"[\w\-]+", voice_id):
            raise ValueError("Identificador de voz inválido")
        with self._lock:
            if voice_id not in self._loaded:
                PiperVoice, _ = _import_piper()
                path = self.voices_dir / f"{voice_id}.onnx"
                if not path.exists():
                    raise FileNotFoundError(f"Voz não instalada: {voice_id}")
                self._loaded[voice_id] = PiperVoice.load(path)
            return self._loaded[voice_id]

    def _synth_sentence(self, sentence: str, voice_id: str, speed: float) -> SynthesizedAudio:
        _, SynthesisConfig = _import_piper()
        voice = self._voice(voice_id)
        cfg = SynthesisConfig(length_scale=1.0 / max(0.5, min(speed, 2.0)))
        pcm = bytearray()
        rate = 22050
        for chunk in voice.synthesize(sentence, syn_config=cfg):
            rate = chunk.sample_rate
            pcm.extend(chunk.audio_int16_bytes)
        return SynthesizedAudio(bytes(pcm), rate, 1)

    async def stream_synthesize(
        self, text: str, voice_id: str, speed: float = 1.0
    ) -> AsyncIterator[SynthesizedAudio]:
        for sentence in split_sentences(text):
            yield await asyncio.to_thread(self._synth_sentence, sentence, voice_id, speed)
