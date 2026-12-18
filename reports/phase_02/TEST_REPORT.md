# Fase 2 — Local AI Engine

**Estado:** `VALIDATED` · 2026-12-18

## PC Windows do utilizador (2026-12-18)

Ambiente: Windows 11 Home 10.0.26300, Windows PowerShell 5.1, Python 3.12.10, Node 22.14.0,
Ollama 0.40.22, `qwen3.5:9b-q4_K_M`.

- `.\language-studio.ps1 test` → backend **51 passed**, 6 deselected. Frontend vitest **falha ao arrancar**
  (Node 22.14 < 22.19 exigido por undici 8 / jsdom 31; ver KNOWN_ISSUES). Problema de ambiente, não de código.
- `.\language-studio.ps1 test -RealModels` → **6 passed** (inclui `test_llm_answers_in_language[es]` e `[en]`).

## Ambiente cloud (2026-12-17, histórico)

Ubuntu 24.04 sem GPU e sem acesso a modelos: protocolo Ollama com MockTransport e FakeLLM;
45 passed backend, 6 passed frontend.
