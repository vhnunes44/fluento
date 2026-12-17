# Fase 2 — Local AI Engine

**Estado:** `IMPLEMENTED_UNVERIFIED` · 2026-12-17

## Trabalho realizado

- Contratos `LLMProvider/STTProvider/TTSProvider/VADProvider` com `Capabilities` e `health()` real
- `OllamaProvider`: streaming NDJSON, `think=false`, `format` (JSON schema), `keep_alive`, métricas do runtime, erros explícitos sem fallback
- Registry de idiomas (`language_packs/*.json`) com capacidades de voz calculadas em runtime
- Prompt de conversação versionado (`prompts/agents/conversation/v1.md`)
- Conversa por texto em streaming via SSE, com histórico limitado a 12 turnos
- `benchmarks/llm_multilingual.py` (en/es/fr/it/de: TTFT, tokens/s, carregamento, respostas guardadas)
- Endpoint `/api/models/llm` e `/api/system/status`

## Ficheiros criados

- `backend/app/providers/*`
- `backend/app/languages/registry.py`
- `backend/app/application/*`
- `prompts/`
- `benchmarks/llm_multilingual.py`

Ficheiros alterados: nenhum (repositório estava vazio).

Decisões técnicas: ver `docs/ARCHITECTURE_DECISIONS.md`.
