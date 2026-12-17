---
name: quality-gate
description: Verificar o quality gate de uma fase do Language Studio e registar evidências sem inflacionar resultados.
---
1. Copiar o critério exato da fase (`docs/ROADMAP.md` / master prompt secção 28).
2. Para cada critério, listar a evidência: comando, saída, ficheiro de benchmark, captura.
3. Distinguir: testado com fakes / testado com modelos reais / testado no hardware alvo / testado offline.
4. Estado final: VALIDATED só se todos os critérios têm evidência real; senão PARTIALLY_VALIDATED, IMPLEMENTED_UNVERIFIED, BLOCKED ou FAILED.
5. Escrever em `reports/phase_XX/QUALITY_GATE_REPORT.md`.
