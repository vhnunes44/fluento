# Fase 2 — Local AI Engine

**Estado:** `VALIDATED` · 2026-12-18

## Objetivos

- Providers
- Integração Ollama
- Model registry
- Streaming de texto
- Gestão de modelos
- Schemas estruturados
- Benchmark multilingue

## Resultado

- Contratos `LLMProvider/STTProvider/TTSProvider/VADProvider` com `Capabilities` e `health()` real
- `OllamaProvider`: streaming NDJSON, `think=false`, `format` (JSON schema), `keep_alive`, métricas do runtime, erros explícitos sem fallback
- Registry de idiomas (`language_packs/*.json`) com capacidades de voz calculadas em runtime
- Prompt de conversação versionado (`prompts/agents/conversation/v1.md`)
- Conversa por texto em streaming via SSE, com histórico limitado a 12 turnos
- `benchmarks/llm_multilingual.py` (en/es/fr/it/de: TTFT, tokens/s, carregamento, respostas guardadas)
- Endpoint `/api/models/llm` e `/api/system/status`

## Próximos passos

- Validado no PC (ver QUALITY_GATE_REPORT). Seguinte: avaliação estruturada da correção (Fase 6); medir 4b se for preciso um perfil mais leve
