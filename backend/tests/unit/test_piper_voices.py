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
