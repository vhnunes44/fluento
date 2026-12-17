---
name: model-evaluation
description: Avaliar e comparar LLMs locais (Ollama) para o Language Studio com medições reais.
---
1. Confirmar no ollama.com a existência da tag, tamanho e licença antes de propor o download; pedir autorização para downloads grandes.
2. `.\language-studio.ps1 benchmark -Models a,b` → `reports/benchmarks/llm_*.json`.
3. Comparar TTFT, tokens/s, carregamento, e ler as respostas: idioma certo, comprimento ≤ 3 frases, correção por reformulação, pergunta final, ausência de regras inventadas.
4. Registar a decisão em `docs/ARCHITECTURE_DECISIONS.md` e atualizar `docs/FEASIBILITY_REPORT.md` com os valores medidos.
