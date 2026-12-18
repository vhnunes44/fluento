# Fase 0 — Discovery e prova de viabilidade

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-17

Ambiente: Ambiente de desenvolvimento cloud (Ubuntu 24.04, 4 vCPU, 16 GB RAM, sem GPU, sem acesso a huggingface.co nem ao registo Ollama). **Não é o PC do utilizador.**

## Testes executados

- Parse sem erros de ambos os scripts PowerShell (pwsh 7.7)
- hardware-discovery.ps1 executado em pwsh/Linux: gera JSON e Markdown; classificou o contentor como low_resource (resultado descartado, não é o PC)

Comandos: `cd backend && python -m pytest -q` → 45 passed, 6 deselected (real_models); `cd frontend && npx vitest run` → 6 passed.
