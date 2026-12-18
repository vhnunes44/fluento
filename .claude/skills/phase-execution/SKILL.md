---
name: phase-execution
description: Executar uma fase do roadmap do Language Studio de forma incremental, com relatório e quality gate.
---
1. Ler `docs/PROJECT_STATE.md` e `docs/ROADMAP.md`; confirmar que as dependências da fase estão VALIDATED ou explicitamente aceites.
2. Planear subtarefas pequenas; implementar uma de cada vez com testes.
3. Correr `pytest -q`, `ruff check`, `npm test`, `npm run typecheck`.
4. Criar/atualizar `reports/phase_XX/` (SUMMARY, IMPLEMENTATION_REPORT, TEST_REPORT, QUALITY_GATE_REPORT, PERFORMANCE_REPORT, KNOWN_ISSUES, GIT_REPORT, MANIFEST.json).
5. Usar apenas os estados oficiais; nada sem prova é VALIDATED.
6. Atualizar `docs/PROJECT_STATE.md` e fazer commits `tipo(âmbito): …`.
