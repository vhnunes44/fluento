"""VAD com Silero (modelo ONNX incluído no pacote faster-whisper; licença MIT).

Evita dependência de PyTorch. Se faster-whisper não estiver instalado, usa-se
o ``EnergyVAD`` (simples, declarado como tal).
"""

from __future__ import annotations

import numpy as np

from app.providers.base import Capabilities, ProviderHealth, ProviderStatus, SpeechSpan, VADProvider

SR = 16000


class SileroVAD(VADProvider):
    name = "silero"

    def __init__(self, threshold: float = 0.5, min_silence_ms: int = 500, speech_pad_ms: int = 200):
        self.threshold = threshold
        self.min_silence_ms = min_silence_ms
        self.speech_pad_ms = speech_pad_ms

    def capabilities(self) -> Capabilities:
        return Capabilities(notes="Silero VAD v6 (ONNX), independente do idioma.")

    async def health(self) -> ProviderHealth:
        try:
            from faster_whisper.vad import get_speech_timestamps  # noqa: F401
        except ImportError:
            return ProviderHealth(ProviderStatus.NOT_INSTALLED, "faster-whisper não instalado")
        return ProviderHealth(ProviderStatus.AVAILABLE, "Silero VAD (via faster-whisper)")

    def speech_spans(self, audio_16k_mono: np.ndarray) -> list[SpeechSpan]:
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        opts = VadOptions(
            threshold=self.threshold,
            min_silence_duration_ms=self.min_silence_ms,
            speech_pad_ms=self.speech_pad_ms,
        )
        stamps = get_speech_timestamps(audio_16k_mono.astype(np.float32), vad_options=opts)
        return [SpeechSpan(s["start"] / SR, s["end"] / SR) for s in stamps]


class EnergyVAD(VADProvider):
    """Fallback por energia RMS. Menos robusto a ruído; usado apenas sem Silero."""

    name = "energy"

    def __init__(self, threshold_db: float = -40.0, frame_ms: int = 30, min_silence_ms: int = 400):
        self.threshold_db = threshold_db
        self.frame = int(SR * frame_ms / 1000)
        self.min_silence_frames = max(1, min_silence_ms // frame_ms)

    def capabilities(self) -> Capabilities:
        return Capabilities(notes="Fallback por energia; sensível a ruído de fundo.")

    async def health(self) -> ProviderHealth:
        return ProviderHealth(ProviderStatus.AVAILABLE, "VAD por energia (fallback)")

    def speech_spans(self, audio_16k_mono: np.ndarray) -> list[SpeechSpan]:
        a = audio_16k_mono.astype(np.float32)
        n = len(a) // self.frame
        if n == 0:
            return []
        frames = a[: n * self.frame].reshape(n, self.frame)
        rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
        voiced = 20 * np.log10(rms) > self.threshold_db
        spans: list[SpeechSpan] = []
        start = None
        silence = 0
        for i, v in enumerate(voiced):
            if v:
                if start is None:
                    start = i
                silence = 0
            elif start is not None:
                silence += 1
                if silence >= self.min_silence_frames:
                    spans.append(SpeechSpan(start * self.frame / SR, (i - silence + 1) * self.frame / SR))
                    start, silence = None, 0
        if start is not None:
            spans.append(SpeechSpan(start * self.frame / SR, n * self.frame / SR))
        return spans
