"""STT local com faster-whisper (CTranslate2). Licença MIT.

Nunca descarrega modelos implicitamente: ``local_files_only=True``.
O download é uma ação explícita (``scripts/download_models.py``).
"""

from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path

import numpy as np

from app.providers.base import (
    Capabilities,
    ProviderHealth,
    ProviderStatus,
    STTProvider,
    Transcript,
    TranscriptSegment,
)

log = logging.getLogger(__name__)

# Whisper multilingue cobre os idiomas prioritários; qualidade varia por idioma e tamanho do modelo.
WHISPER_LANGS = frozenset(
    {
        "en",
        "es",
        "fr",
        "it",
        "de",
        "pt",
        "nl",
        "pl",
        "ru",
        "tr",
        "el",
        "ar",
        "zh",
        "ja",
        "ko",
    }
)


def _model_dir(models_dir: Path, model: str) -> Path:
    return models_dir / f"faster-whisper-{model}"


class FasterWhisperProvider(STTProvider):
    name = "faster-whisper"

    def __init__(self, model: str, models_dir: Path, device: str = "auto", compute_type: str = "auto"):
        self.model_name = model
        self.models_dir = Path(models_dir)
        self.device = device
        self.compute_type = compute_type
        self._model = None
        self.active_device: str | None = None  # dispositivo efetivo após carregar (cuda/cpu)
        self._lock = threading.Lock()

    def capabilities(self) -> Capabilities:
        return Capabilities(
            streaming=False,
            languages=WHISPER_LANGS,
            word_timestamps=True,
            language_detection=True,
            notes="Transcrição não é avaliação de pronúncia (requisito 13.3).",
        )

    @property
    def model_path(self) -> Path:
        return _model_dir(self.models_dir, self.model_name)

    async def health(self) -> ProviderHealth:
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            return ProviderHealth(
                ProviderStatus.NOT_INSTALLED, "Pacote faster-whisper não instalado (setup -Voice)"
            )
        if not (self.model_path / "model.bin").exists():
            return ProviderHealth(
                ProviderStatus.NOT_INSTALLED,
                f"Modelo Whisper '{self.model_name}' não encontrado em {self.model_path}",
            )
        return ProviderHealth(ProviderStatus.AVAILABLE, f"faster-whisper {self.model_name}", [self.model_name])

    def _load(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                compute = self.compute_type
                if compute == "auto":
                    compute = "default"
                log.info("A carregar Whisper %s (device=%s, compute=%s)", self.model_name, self.device, compute)
                model = WhisperModel(
                    str(self.model_path), device=self.device, compute_type=compute, local_files_only=True
                )
                if self.device == "auto" and getattr(getattr(model, "model", None), "device", "cpu") == "cuda":
                    # Com device=auto o CTranslate2 escolhe CUDA se houver GPU NVIDIA, mesmo sem as DLLs
                    # cuBLAS 12/cuDNN 9; o erro só surge na 1.ª transcrição. Validar já e cair para CPU.
                    try:
                        list(model.transcribe(np.zeros(16000, dtype=np.float32), beam_size=1)[0])
                    except RuntimeError as e:
                        log.warning("Whisper em CUDA indisponível (%s); a usar CPU int8.", e)
                        model = WhisperModel(
                            str(self.model_path), device="cpu", compute_type="int8", local_files_only=True
                        )
                self._model = model
                self.active_device = getattr(getattr(model, "model", None), "device", self.device)
            return self._model

    def _transcribe_sync(self, audio: np.ndarray, language: str | None) -> Transcript:
        model = self._load()
        lang = language.split("-")[0].lower() if language else None
        segments, info = model.transcribe(audio, language=lang, beam_size=1, vad_filter=False)
        segs = [
            TranscriptSegment(s.start, s.end, s.text.strip(), s.avg_logprob, s.no_speech_prob) for s in segments
        ]
        return Transcript(
            text=" ".join(s.text for s in segs).strip(),
            language=info.language,
            language_probability=info.language_probability,
            segments=segs,
            duration_s=info.duration,
        )

    async def transcribe(self, audio_16k_mono: np.ndarray, language: str | None = None) -> Transcript:
        return await asyncio.to_thread(self._transcribe_sync, audio_16k_mono, language)
