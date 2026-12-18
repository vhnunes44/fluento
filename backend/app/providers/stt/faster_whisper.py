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


def cuda_runtime_available() -> bool:
    """True se as bibliotecas CUDA de que o CTranslate2 4.x precisa carregam neste sistema."""
    import ctypes
    import sys

    names = (
        ("cublas64_12.dll", "cudnn64_9.dll") if sys.platform == "win32" else ("libcublas.so.12", "libcudnn.so.9")
    )
    for n in names:
        try:
            ctypes.CDLL(n)
        except OSError:
            return False
    return True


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

                device, compute = self.device, self.compute_type
                if compute == "auto":
                    compute = "default"
                if device == "auto" and not cuda_runtime_available():
                    # Com device=auto o CTranslate2 escolhe CUDA se houver GPU NVIDIA, mesmo sem as DLLs
                    # cuBLAS 12/cuDNN 9: a 1.ª transcrição falha (ou bloqueia numa thread). Usar CPU.
                    log.warning("Runtime CUDA (cuBLAS 12/cuDNN 9) indisponível; Whisper em CPU int8.")
                    device = "cpu"
                    if compute == "default":
                        compute = "int8"
                log.info("A carregar Whisper %s (device=%s, compute=%s)", self.model_name, device, compute)
                self._model = WhisperModel(
                    str(self.model_path), device=device, compute_type=compute, local_files_only=True
                )
                self.active_device = getattr(getattr(self._model, "model", None), "device", device)
            return self._model

    def _run(self, model, audio: np.ndarray, lang: str | None):
        segments, info = model.transcribe(audio, language=lang, beam_size=1, vad_filter=False)
        segs = [
            TranscriptSegment(s.start, s.end, s.text.strip(), s.avg_logprob, s.no_speech_prob) for s in segments
        ]
        return segs, info

    def _transcribe_sync(
        self, audio: np.ndarray, language: str | None, allowed: tuple[str, ...] | None = None
    ) -> Transcript:
        model = self._load()
        lang = _base(language) if language else None
        allowed_b = tuple(dict.fromkeys(_base(a) for a in allowed)) if allowed and not lang else None
        segs, info = self._run(model, audio, lang)
        prob = info.language_probability
        if allowed_b:
            chosen = choose_language(
                getattr(info, "all_language_probs", None) or [(info.language, prob)],
                allowed_b,
                len(audio) / 16000,
            )
            if chosen != info.language:
                # Detetou um idioma fora do par alvo/nativo (ex.: gl em vez de pt): repetir forçado.
                segs, _ = self._run(model, audio, chosen)
            restricted = _restricted_probs(getattr(info, "all_language_probs", None) or [], allowed_b)
            return Transcript(
                text=" ".join(s.text for s in segs).strip(),
                language=chosen,
                language_probability=restricted.get(chosen, prob),
                segments=segs,
                duration_s=info.duration,
            )
        return Transcript(
            text=" ".join(s.text for s in segs).strip(),
            language=info.language,
            language_probability=prob,
            segments=segs,
            duration_s=info.duration,
        )

    async def transcribe(
        self,
        audio_16k_mono: np.ndarray,
        language: str | None = None,
        allowed_languages: tuple[str, ...] | None = None,
    ) -> Transcript:
        return await asyncio.to_thread(self._transcribe_sync, audio_16k_mono, language, allowed_languages)


# Aceitar a língua nativa só com confiança clara: com sotaque, um aluno a falar espanhol pode ser
# classificado como português. Em dúvida (ou áudio muito curto) fica o idioma alvo.
MIN_OTHER_SHARE = 0.7
MIN_OTHER_DURATION_S = 1.0


def _base(tag: str) -> str:
    return tag.split("-")[0].lower()


def _restricted_probs(all_probs, allowed: tuple[str, ...]) -> dict[str, float]:
    probs = {lang: p for lang, p in all_probs if lang in allowed}
    total = sum(probs.values())
    return {k: v / total for k, v in probs.items()} if total > 0 else {}


def choose_language(all_probs, allowed: tuple[str, ...], duration_s: float) -> str:
    """Escolhe entre ``allowed`` (o 1.º é o preferido/alvo) a partir das probabilidades do Whisper."""
    preferred = allowed[0]
    shares = _restricted_probs(all_probs, allowed)
    if not shares:
        return preferred
    best = max(shares, key=shares.get)
    if best != preferred and (shares[best] < MIN_OTHER_SHARE or duration_s < MIN_OTHER_DURATION_S):
        return preferred
    return best
