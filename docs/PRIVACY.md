# Privacidade

- Todos os dados ficam no PC: base de dados em `data/database`, modelos em `models/` (e na pasta do Ollama).
- Nenhuma telemetria. Nenhuma chamada a serviços externos em funcionamento normal; o único tráfego de rede é para `127.0.0.1` (Ollama).
- Downloads de modelos só por ação explícita, a partir das fontes listadas em `scripts/download_models.py`.
- Gravações de voz: processadas em memória e descartadas; nesta versão não são guardadas em disco.
- O relatório de hardware guarda apenas um hash do nome da máquina.
- `data/`, `models/` e `reports/benchmarks/` estão no `.gitignore` para não irem para o Git por engano.
- Exportação e eliminação de dados por idioma: Fase 8 (memória) e Fase 15.
