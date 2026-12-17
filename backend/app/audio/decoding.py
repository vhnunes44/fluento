"""Descodificação e validação de áudio enviado pelo browser.

Aceita WAV (biblioteca padrão) e, com o extra ``voice``, qualquer formato que o
PyAV (incluído no faster-whisper) descodifique (webm/opus, mp4/aac, ogg).
"""

from __future__ import annotations

import io
import wave

import numpy as np

SR = 16000


class AudioValidationError(ValueError):
    pass


def _resample_linear(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst or len(x) == 0:
        return x
    n = int(round(len(x) * dst / src))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def decode_wav(data: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(data), "rb") as w:
        ch, width, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(frames)
    if width != 2:
        raise AudioValidationError("Apenas WAV PCM de 16 bits é suportado sem o extra de voz")
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return _resample_linear(x, rate, SR)


def decode_with_pyav(data: bytes, max_seconds: float) -> np.ndarray:
    """Descodifica com PyAV diretamente (não usar faster_whisper.audio: incompatível com av>=17)."""
    try:
        import av
    except ImportError as exc:
        raise AudioValidationError("Formato não-WAV requer o extra de voz (PyAV)") from exc
    max_samples = int((max_seconds + 1) * SR)
    chunks: list[np.ndarray] = []
    total = 0
    try:
        with av.open(io.BytesIO(data), mode="r") as container:
            if not container.streams.audio:
                raise AudioValidationError("O ficheiro não contém áudio")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=SR)
            for frame in container.decode(audio=0):
                for out in resampler.resample(frame):
                    arr = out.to_ndarray().reshape(-1)
                    chunks.append(arr)
                    total += len(arr)
                if total > max_samples:
                    raise AudioValidationError(f"Áudio excede {max_seconds:.0f} s")
            for out in resampler.resample(None):
                chunks.append(out.to_ndarray().reshape(-1))
    except AudioValidationError:
        raise
    except Exception as exc:  # PyAV levanta vários tipos (InvalidDataError, etc.)
        raise AudioValidationError(f"Não foi possível descodificar o áudio: {type(exc).__name__}") from exc
    if not chunks:
        raise AudioValidationError("Áudio sem amostras")
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def decode_audio(data: bytes, max_bytes: int, max_seconds: float) -> np.ndarray:
    if not data:
        raise AudioValidationError("Áudio vazio")
    if len(data) > max_bytes:
        raise AudioValidationError(f"Áudio excede {max_bytes // (1024 * 1024)} MB")
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        audio = decode_wav(data)
    else:
        audio = decode_with_pyav(data, max_seconds)
    if len(audio) / SR > max_seconds:
        raise AudioValidationError(f"Áudio excede {max_seconds:.0f} s")
    return audio.astype(np.float32)


def pcm16_to_wav(pcm16: bytes, sample_rate: int, channels: int = 1) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm16)
    return buf.getvalue()
