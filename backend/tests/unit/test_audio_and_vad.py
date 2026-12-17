import numpy as np
import pytest

from app.audio.decoding import AudioValidationError, decode_audio, decode_wav, pcm16_to_wav
from app.providers.vad.silero import EnergyVAD, SileroVAD
from tests.conftest import read_fixture

MB = 1024 * 1024


def test_wav_roundtrip_and_resample():
    pcm = (np.sin(np.linspace(0, 100, 22050)) * 10000).astype(np.int16).tobytes()
    audio = decode_wav(pcm16_to_wav(pcm, 22050))
    assert abs(len(audio) - 16000) <= 1
    assert audio.dtype == np.float32 and np.abs(audio).max() <= 1.0


def test_limits_enforced():
    with pytest.raises(AudioValidationError):
        decode_audio(b"", MB, 10)
    with pytest.raises(AudioValidationError):
        decode_audio(b"x" * (MB + 1), MB, 10)
    with pytest.raises(AudioValidationError):
        decode_audio(read_fixture("es_hola.wav"), MB, 1.0)


def test_garbage_rejected():
    with pytest.raises(AudioValidationError):
        decode_audio(b"not audio at all" * 10, MB, 10)


def test_webm_opus_decodes_via_pyav():
    pytest.importorskip("av")
    audio = decode_audio(read_fixture("es_hola.webm"), MB, 30)
    assert 3.0 < len(audio) / 16000 < 8.0


@pytest.mark.parametrize("vad", [SileroVAD(), EnergyVAD()], ids=["silero", "energy"])
def test_vad_detects_speech_in_synthetic_fixture(vad):
    if isinstance(vad, SileroVAD):
        pytest.importorskip("faster_whisper")
    audio = decode_wav(read_fixture("es_hola.wav"))
    spans = vad.speech_spans(audio)
    assert spans, "deveria detetar fala"
    # fixture: 1 s de silêncio + fala + 1 s de silêncio
    assert spans[0].start_s > 0.5
    assert spans[-1].end_s < len(audio) / 16000 - 0.5


@pytest.mark.parametrize("vad", [SileroVAD(), EnergyVAD()], ids=["silero", "energy"])
def test_vad_silence(vad):
    if isinstance(vad, SileroVAD):
        pytest.importorskip("faster_whisper")
    assert vad.speech_spans(decode_wav(read_fixture("silence_2s.wav"))) == []
