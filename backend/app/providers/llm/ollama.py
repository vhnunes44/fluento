"""Provider LLM para o runtime local Ollama (API REST em http://127.0.0.1:11434).

Referência da API: https://github.com/ollama/ollama/blob/main/docs/api.md
Apenas fala com o URL configurado (por defeito localhost). Não há fallback cloud.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from app.providers.base import (
    Capabilities,
    ChatMessage,
    GenerationOptions,
    LLMChunk,
    LLMProvider,
    ProviderHealth,
    ProviderStatus,
)


class OllamaError(RuntimeError):
    pass


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(
        self,
        base_url: str,
        timeout_s: float = 180.0,
        keep_alive: str = "10m",
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = httpx.Timeout(timeout_s, connect=5.0)
        self.keep_alive = keep_alive
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, transport=self._transport)

    def capabilities(self) -> Capabilities:
        # As capacidades multilingues dependem do modelo carregado; não são declaradas aqui.
        return Capabilities(
            streaming=True,
            structured_output=True,
            notes="Idiomas dependem do modelo; validar com benchmarks/llm_multilingual.py.",
        )

    async def health(self) -> ProviderHealth:
        try:
            async with self._client() as c:
                v = await c.get("/api/version")
                v.raise_for_status()
                tags = await c.get("/api/tags")
                tags.raise_for_status()
        except httpx.ConnectError:
            return ProviderHealth(ProviderStatus.UNREACHABLE, f"Ollama não responde em {self.base_url}")
        except httpx.HTTPError as exc:
            return ProviderHealth(ProviderStatus.ERROR, f"Erro ao contactar Ollama: {exc}")
        models = [m.get("name", "") for m in tags.json().get("models", [])]
        version = v.json().get("version", "?")
        if not models:
            return ProviderHealth(ProviderStatus.NOT_INSTALLED, f"Ollama {version} ativo, sem modelos instalados")
        return ProviderHealth(ProviderStatus.AVAILABLE, f"Ollama {version}", models)

    async def list_models(self) -> list[dict]:
        async with self._client() as c:
            r = await c.get("/api/tags")
            r.raise_for_status()
            return r.json().get("models", [])

    async def stream_chat(
        self, model: str, messages: list[ChatMessage], options: GenerationOptions | None = None
    ) -> AsyncIterator[LLMChunk]:
        opts = options or GenerationOptions()
        body: dict = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True,
            "keep_alive": self.keep_alive,
            "think": opts.think,
            "options": {"temperature": opts.temperature, "num_predict": opts.max_tokens},
        }
        if opts.json_schema is not None:
            body["format"] = opts.json_schema

        async with self._client() as c:
            try:
                async with c.stream("POST", "/api/chat", json=body) as resp:
                    if resp.status_code != 200:
                        detail = (await resp.aread()).decode("utf-8", "replace")[:300]
                        raise OllamaError(f"Ollama devolveu {resp.status_code}: {detail}")
                    async for line in resp.aiter_lines():
                        if not line.strip():
                            continue
                        data = json.loads(line)
                        if "error" in data:
                            raise OllamaError(str(data["error"]))
                        text = (data.get("message") or {}).get("content", "")
                        if data.get("done"):
                            yield LLMChunk(
                                text=text,
                                done=True,
                                eval_count=data.get("eval_count"),
                                eval_duration_ns=data.get("eval_duration"),
                                prompt_eval_duration_ns=data.get("prompt_eval_duration"),
                                load_duration_ns=data.get("load_duration"),
                            )
                            return
                        if text:
                            yield LLMChunk(text=text)
            except httpx.ConnectError as exc:
                raise OllamaError(f"Ollama não responde em {self.base_url}. Está a correr?") from exc
