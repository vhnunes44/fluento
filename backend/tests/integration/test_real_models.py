"""Validação com modelos REAIS no PC (quality gates das Fases 2 e 3).

Ignorados por defeito. Correr no PC com: .\\language-studio.ps1 test -RealModels
(equivale a ``pytest -m real_models``). Não usam fakes.
"""

from __future__ import annotations

import pytest

from app.audio.decoding import decode_wav
from app.config.settings import get_settings
from app.providers.base import ChatMessage, GenerationOptions
from app.providers.llm.ollama import OllamaProvider
from app.providers.stt.faster_whisper import FasterWhisperProvider
from app.providers.tts.piper import PiperProvider
from tests.conftest import read_fixture

pytestmark = pytest.mark.real_models


@pytest.fixture(scope="module")
def s():
    return get_settings()


@pytest.mark.parametrize(
    "lang,prompt,keywords",
    [
        ("es", "Responde solo en español: ¿cómo se dice 'obrigado' en español?", ["gracias"]),
        ("en", "Answer only in English: what is the English word for 'obrigado'?", ["thank"]),
    ],
)
async def test_llm_answers_in_language(s, lang, prompt, keywords):
    llm = OllamaProvider(s.ollama_url)
    h = await llm.health()
    assert h.ok, h.detail
    assert s.llm_model in h.models, f"Modelo {s.llm_model} não instalado; instalados: {h.models}"
    out = await llm.chat(s.llm_model, [ChatMessage("user", prompt)], GenerationOptions(max_tokens=60))
    assert any(k in out.lower() for k in keywords), out


@pytest.mark.parametrize(
    "fixture,lang,expect", [("es_hola.wav", "es", "portugal"), ("en_hello.wav", "en", "portugal")]
)
async def test_whisper_transcribes_fixture(s, fixture, lang, expect):
    stt = FasterWhisperProvider(s.stt_model, s.stt_models_dir, s.stt_device, s.stt_compute_type)
    h = await stt.health()
    assert h.ok, h.detail
    t = await stt.transcribe(decode_wav(read_fixture(fixture)), language=lang)
    assert expect in t.text.lower(), t.text


@pytest.mark.parametrize(
    "fixture,expect_lang,expect_text",
    [
        # pt_ola.wav: voz pt-PT "Helia" do Windows (OneCore), gerada no PC do utilizador.
        ("pt_ola.wav", "pt", "portugal"),
        ("es_hola.wav", "es", "portugal"),
    ],
)
async def test_whisper_detects_native_vs_target_language(s, fixture, expect_lang, expect_text):
    """Sessão es-ES: português não pode ser 'traduzido' para espanhol pelo STT."""
    stt = FasterWhisperProvider(s.stt_model, s.stt_models_dir, s.stt_device, s.stt_compute_type)
    t = await stt.transcribe(decode_wav(read_fixture(fixture)), allowed_languages=("es", "pt"))
    assert t.language == expect_lang, (t.language, t.text)
    assert expect_text in t.text.lower(), t.text


@pytest.mark.parametrize("prefix", ["es_ES", "en_GB"])
async def test_piper_synthesizes(s, prefix):
    tts = PiperProvider(s.tts_voices_dir)
    voices = [v for v in tts.list_voices() if v.id.startswith(prefix)]
    assert voices, f"Sem voz {prefix} instalada"
    chunks = [c async for c in tts.stream_synthesize("Hola. Hello.", voices[0].id)]
    assert sum(len(c.pcm16) for c in chunks) > 10000


async def test_piper_multi_speaker_voice_uses_selected_speaker(s):
    tts = PiperProvider(s.tts_voices_dir)
    ids = {v.id for v in tts.list_voices()}
    if "es_ES-sharvard-medium#F" not in ids:
        pytest.skip("Voz es_ES-sharvard-medium não instalada")
    out = {}
    for spk in ("F", "M"):
        chunks = [c async for c in tts.stream_synthesize("Hola, ¿qué tal?", f"es_ES-sharvard-medium#{spk}")]
        out[spk] = b"".join(c.pcm16 for c in chunks)
        assert len(out[spk]) > 10000
    assert out["F"] != out["M"]
