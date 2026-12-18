from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from app.application.conversation import VAD_PAD_S, trim_to_speech
from app.audio.decoding import SR


def _span(a: float, b: float):
    return SimpleNamespace(start_s=a, end_s=b)


def test_trim_keeps_margin_around_speech():
    audio = np.arange(5 * SR, dtype=np.float32)
    out = trim_to_speech(audio, [_span(1.0, 2.0), _span(2.5, 3.0)])
    assert out[0] == int((1.0 - VAD_PAD_S) * SR)
    assert len(out) == int((3.0 + VAD_PAD_S) * SR) - int((1.0 - VAD_PAD_S) * SR)


def test_trim_clamps_to_audio_bounds():
    audio = np.zeros(2 * SR, dtype=np.float32)
    out = trim_to_speech(audio, [_span(0.05, 1.95)])
    assert len(out) == len(audio)
