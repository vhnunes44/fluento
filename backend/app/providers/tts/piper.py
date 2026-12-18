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
# Vozes com vários locutores (ex.: es_ES-sharvard-medium tem M e F): id "<voz>#<locutor>".
SPEAKER_SEP = "#"
_VOICE_ID_RE = re.compile(r"([\w\-]+)(?:#(\w+))?")


def split_voice_id(voice_id: str) -> tuple[str, str | None]:
    """'es_ES-sharvard-medium#F' -> ('es_ES-sharvard-medium', 'F'). Rejeita caminhos/caracteres inválidos."""
    m = _VOICE_ID_RE.fullmatch(voice_id)
    if not m:
        raise ValueError("Identificador de voz inválido")
    return m.group(1), m.group(2)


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
            base_name = vid.split("-")[1] if "-" in vid else vid
            speakers = meta.get("speaker_id_map") or {}
            # Um locutor: a voz tal como está. Vários: uma entrada por locutor (ex.: "sharvard F").
            entries = [(f"{vid}{SPEAKER_SEP}{spk}", f"{base_name} {spk}") for spk in speakers] or [
                (vid, base_name)
            ]
            for entry_id, name in entries:
                voices.append(
                    Voice(
                        id=entry_id,
                        language_tag=lang.replace("_", "-"),
                        name=name,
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
        voice_id, _ = split_voice_id(voice_id)
        with self._lock:
            if voice_id not in self._loaded:
                PiperVoice, _ = _import_piper()
                path = self.voices_dir / f"{voice_id}.onnx"
                if not path.exists():
                    raise FileNotFoundError(f"Voz não instalada: {voice_id}")
                self._loaded[voice_id] = PiperVoice.load(path)
            return self._loaded[voice_id]

    @staticmethod
    def _speaker_id(voice_id: str, voice) -> int | None:
        _, speaker = split_voice_id(voice_id)
        if speaker is None:
            return None
        id_map = getattr(getattr(voice, "config", None), "speaker_id_map", None) or {}
        if speaker not in id_map:
            raise ValueError(f"Locutor '{speaker}' não existe na voz {voice_id}")
        return id_map[speaker]

    def _synth_sentence(self, sentence: str, voice_id: str, speed: float) -> SynthesizedAudio:
        _, SynthesisConfig = _import_piper()
        voice = self._voice(voice_id)
        cfg = SynthesisConfig(
            speaker_id=self._speaker_id(voice_id, voice),
            length_scale=1.0 / max(0.5, min(speed, 2.0)),
        )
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
