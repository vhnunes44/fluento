# Fase 2 — Local AI Engine

**Estado:** `IMPLEMENTED_UNVERIFIED` · 2026-12-17

Ambiente: Ambiente de desenvolvimento cloud (Ubuntu 24.04, 4 vCPU, 16 GB RAM, sem GPU, sem acesso a huggingface.co nem ao registo Ollama). **Não é o PC do utilizador.**

## Testes executados

- Protocolo Ollama testado com respostas HTTP gravadas (MockTransport): parsing, health, sem modelos, inacessível, 404
- Fluxo de texto testado com FakeLLM (não prova o modelo)
- `test_real_models.py::test_llm_answers_in_language` (es, en) escrito, **não executado**

Comandos: `cd backend && python -m pytest -q` → 45 passed, 6 deselected (real_models); `cd frontend && npx vitest run` → 6 passed.
