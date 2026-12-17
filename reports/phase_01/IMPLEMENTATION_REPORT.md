# Fase 1 — Foundation

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-17

## Trabalho realizado

- FastAPI monólito modular; configuração `LS_*` (pydantic-settings); só localhost; TrustedHost + CORS restrito
- SQLite (WAL, foreign keys) + SQLAlchemy 2 + Alembic (migração 0001, aplicada no arranque); seed idempotente de utilizador e 5 professores
- React 19 + TS 5.9 + Vite 8 + Tailwind 4; pt-PT/en; modo escuro; frontend compilado servido pelo backend
- `language-studio.ps1`: setup, doctor, start, stop, status, restart, test, benchmark, models, backup, restore
- pytest + Vitest

## Ficheiros criados

- `backend/app/{main.py,config,infrastructure,api}`
- `backend/migrations`
- `frontend/*`
- `language-studio.ps1`

Ficheiros alterados: nenhum (repositório estava vazio).

Decisões técnicas: ver `docs/ARCHITECTURE_DECISIONS.md`.
