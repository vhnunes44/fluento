# Instruções para agentes de desenvolvimento

Language Studio: app pessoal de idiomas com IA local. Especificação: master prompt do utilizador; resumo em `docs/REQUIREMENTS.md`.

## Antes de trabalhar
1. Ler `docs/PROJECT_STATE.md` (fase atual, pendentes, próxima tarefa). Não reler o repositório inteiro.
2. Ler o relatório da fase em `reports/phase_XX/` e as ADR relevantes em `docs/ARCHITECTURE_DECISIONS.md`.

## Regras
- Responder e documentar em português europeu.
- Local-first: nada de APIs cloud, telemetria ou downloads implícitos.
- Nunca inventar resultados de testes ou benchmarks. Fakes (`backend/tests/fakes.py`) não provam modelos.
- Estados válidos: NOT_STARTED, IN_PROGRESS, BLOCKED, IMPLEMENTED_UNVERIFIED, PARTIALLY_VALIDATED, VALIDATED, FAILED, DEFERRED.
- Schema só por migração Alembic. Prompts em `prompts/agents/<agente>/vN.md`.
- Não commitar `data/`, `models/`, bases de dados, gravações.

## Verificação
```bash
cd backend && .venv/bin/python -m pytest -q && .venv/bin/ruff check app tests
cd frontend && npm test && npm run typecheck
```
No Windows: `.\language-studio.ps1 test` (e `-RealModels` com modelos instalados).

## No fim de cada bloco
Atualizar `docs/PROJECT_STATE.md`, o relatório da fase e `docs/KNOWN_ISSUES.md`; commits pequenos `tipo(âmbito): …`.
