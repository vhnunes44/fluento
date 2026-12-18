# Fase 2 — Local AI Engine

**Estado:** `VALIDATED` · 2026-12-18 (PC Windows do utilizador)

| Critério | Estado | Evidência |
|---|---|---|
| Comunicação real com ≥1 LLM local | `VALIDATED` | Ollama 0.40.22 + `qwen3.5:9b-q4_K_M`; `test -RealModels` (LLM) 2/2 passed; benchmark com streaming real |
| Respostas em espanhol e inglês | `VALIDATED` | `test_llm_answers_in_language[es,en]` passed; benchmark: respostas em es/en/fr/it/de no idioma pedido (ver PERFORMANCE_REPORT) |

**Estado do quality gate:** `VALIDATED`

Limites: qualidade pedagógica avaliada só por leitura humana de 10 respostas curtas; não foi feita
avaliação estruturada (fica para a Fase 6). `qwen3.5:4b` e `2b` não foram medidos (não instalados).
