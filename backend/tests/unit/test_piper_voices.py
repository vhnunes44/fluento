import json

import pytest

from app.providers.base import ProviderStatus
from app.providers.tts.piper import PiperProvider


def test_lists_installed_voices(tmp_path):
    (tmp_path / "es_ES-davefx-medium.onnx").write_bytes(b"x")
    (tmp_path / "es_ES-davefx-medium.onnx.json").write_text(
        json.dumps({"language": {"code": "es_ES"}, "audio": {"quality": "medium"}})
    )
    (tmp_path / "orphan.onnx.json").write_text("{}")  # sem .onnx: ignorado
    voices = PiperProvider(tmp_path).list_voices()
    assert [(v.id, v.language_tag) for v in voices] == [("es_ES-davefx-medium", "es-ES")]
    assert PiperProvider(tmp_path).capabilities().supports_language("es-ES")


async def test_health_without_voices(tmp_path):
    h = await PiperProvider(tmp_path).health()
    assert h.status in (ProviderStatus.NOT_INSTALLED,)


def test_rejects_path_traversal(tmp_path):
    with pytest.raises(ValueError):
        PiperProvider(tmp_path)._voice("../../etc/passwd")


def test_multi_speaker_voice_lists_one_entry_per_speaker(tmp_path):
    (tmp_path / "es_ES-sharvard-medium.onnx").write_bytes(b"x")
    (tmp_path / "es_ES-sharvard-medium.onnx.json").write_text(
        json.dumps({"language": {"code": "es_ES"}, "num_speakers": 2, "speaker_id_map": {"M": 0, "F": 1}})
    )
    voices = PiperProvider(tmp_path).list_voices()
    assert [(v.id, v.name) for v in voices] == [
        ("es_ES-sharvard-medium#M", "sharvard M"),
        ("es_ES-sharvard-medium#F", "sharvard F"),
    ]


def test_split_voice_id_and_speaker_lookup():
    from types import SimpleNamespace

    from app.providers.tts.piper import split_voice_id

    assert split_voice_id("es_ES-sharvard-medium#F") == ("es_ES-sharvard-medium", "F")
    assert split_voice_id("es_ES-davefx-medium") == ("es_ES-davefx-medium", None)
    for bad in ("../x#F", "a#../b", "a#F#M", "a b"):
        with pytest.raises(ValueError):
            split_voice_id(bad)
    voice = SimpleNamespace(config=SimpleNamespace(speaker_id_map={"M": 0, "F": 1}))
    assert PiperProvider._speaker_id("es_ES-sharvard-medium#F", voice) == 1
    assert PiperProvider._speaker_id("es_ES-davefx-medium", voice) is None
    with pytest.raises(ValueError):
        PiperProvider._speaker_id("es_ES-sharvard-medium#X", voice)
