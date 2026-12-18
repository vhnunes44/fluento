# Fase 3 — Voice Engine

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-18 (PC Windows do utilizador)

| Critério | Estado | Evidência |
|---|---|---|
| Conversa por voz real | `PARTIALLY_VALIDATED` | Pipeline completo VAD → Whisper → qwen3.5:9b → Piper com modelos reais, pelo mesmo `ConversationService` da app (`benchmarks/voice_pipeline.py`, 3 execuções × 2 idiomas). Áudio de entrada = fixtures sintéticas (espeak-ng), **não** microfone real; teste manual no browser por fazer |
| Offline | `NOT_STARTED` | Não testado sem rede |
| ≥2 idiomas | `VALIDATED` | es-ES (voz davefx) e en-GB (voz alba): transcrição correta e resposta no idioma; `test -RealModels` 6/6 |

**Estado do quality gate:** `PARTIALLY_VALIDATED`

Para fechar: conversa manual com microfone no browser (es e en) e repetir com a rede desligada.
