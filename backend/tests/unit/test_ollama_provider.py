"""Testa o parsing do protocolo Ollama com respostas gravadas (MockTransport).

Isto valida o cliente HTTP, não o modelo. A validação real está em
``tests/integration/test_real_models.py`` (marcador ``real_models``).
"""

import json

import httpx
import pytest

from app.providers.base import ChatMessage, GenerationOptions, ProviderStatus
from app.providers.llm.ollama import OllamaError, OllamaProvider


def _ndjson(*objs):
    return "\n".join(json.dumps(o) for o in objs).encode()


def handler_ok(request: httpx.Request):
    if request.url.path == "/api/version":
        return httpx.Response(200, json={"version": "0.13.0"})
    if request.url.path == "/api/tags":
        return httpx.Response(200, json={"models": [{"name": "qwen3.5:4b"}]})
    if request.url.path == "/api/chat":
        body = json.loads(request.content)
        assert body["stream"] is True and body["think"] is False
        assert body["options"]["num_predict"] == 50
        assert body["format"] == {"type": "object"}
        return httpx.Response(
            200,
            content=_ndjson(
                {"message": {"role": "assistant", "content": "¡Ho"}, "done": False},
                {"message": {"role": "assistant", "content": "la!"}, "done": False},
                {
                    "message": {"role": "assistant", "content": ""},
                    "done": True,
                    "eval_count": 3,
                    "eval_duration": 100_000_000,
                    "load_duration": 5_000_000,
                },
            ),
        )
    return httpx.Response(404)


async def test_stream_chat_parses_ndjson():
    p = OllamaProvider("http://ollama.test", transport=httpx.MockTransport(handler_ok))
    chunks = [
        c
        async for c in p.stream_chat(
            "qwen3.5:4b",
            [ChatMessage("user", "hola")],
            GenerationOptions(max_tokens=50, json_schema={"type": "object"}),
        )
    ]
    assert "".join(c.text for c in chunks) == "¡Hola!"
    assert chunks[-1].done and chunks[-1].eval_count == 3


async def test_health_lists_models():
    p = OllamaProvider("http://ollama.test", transport=httpx.MockTransport(handler_ok))
    h = await p.health()
    assert h.status is ProviderStatus.AVAILABLE and h.models == ["qwen3.5:4b"]


async def test_health_no_models():
    def h(req):
        if req.url.path == "/api/version":
            return httpx.Response(200, json={"version": "x"})
        return httpx.Response(200, json={"models": []})

    p = OllamaProvider("http://ollama.test", transport=httpx.MockTransport(h))
    assert (await p.health()).status is ProviderStatus.NOT_INSTALLED


async def test_unreachable_reported_not_hidden():
    def boom(req):
        raise httpx.ConnectError("refused")

    p = OllamaProvider("http://ollama.test", transport=httpx.MockTransport(boom))
    assert (await p.health()).status is ProviderStatus.UNREACHABLE
    with pytest.raises(OllamaError):
        async for _ in p.stream_chat("m", [ChatMessage("user", "x")]):
            pass


async def test_model_error_raised():
    def h(req):
        return httpx.Response(404, json={"error": "model 'x' not found"})

    p = OllamaProvider("http://ollama.test", transport=httpx.MockTransport(h))
    with pytest.raises(OllamaError, match="404"):
        async for _ in p.stream_chat("x", [ChatMessage("user", "x")]):
            pass
