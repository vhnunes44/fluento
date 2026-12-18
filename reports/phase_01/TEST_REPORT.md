# Fase 1 — Foundation

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-17

Ambiente: Ambiente de desenvolvimento cloud (Ubuntu 24.04, 4 vCPU, 16 GB RAM, sem GPU, sem acesso a huggingface.co nem ao registo Ollama). **Não é o PC do utilizador.**

## Testes executados

- pytest: 45 passados (inclui migrações, persistência após reinício da app, rejeição de Host externo)
- Vitest: 6 passados; `tsc -b` sem erros; `vite build` OK
- pwsh 7 (Linux): start → status → backup → stop → restore executados com sucesso; stop terminou só o PID registado
- Teste de UI com Playwright (Chromium) contra o backend real e um servidor Ollama **simulado**: sessão criada, resposta em streaming mostrada, latência mostrada

Comandos: `cd backend && python -m pytest -q` → 45 passed, 6 deselected (real_models); `cd frontend && npx vitest run` → 6 passed.
