# Guia de desenvolvimento

## Pré-requisitos (Windows)

- Python 3.11–3.13 (python.org, "Add to PATH")
- Node.js LTS
- Git
- Ollama para Windows (https://ollama.com/download/windows) — instalação por utilizador
- Opcional para GPU NVIDIA no STT: CUDA 12 + cuDNN 9 (ver README do faster-whisper)

FFmpeg não é necessário: o PyAV inclui as bibliotecas.

## Comandos

```powershell
.\language-studio.ps1 setup            # dependências, frontend, base de dados (idempotente)
.\language-studio.ps1 setup -Voice     # + faster-whisper e Piper
.\language-studio.ps1 models           # lista modelos, tamanhos, licenças
.\language-studio.ps1 models -Download ollama:qwen3.5:4b,whisper:small,piper:es_ES-davefx-medium -Yes
.\language-studio.ps1 start            # http://127.0.0.1:8765
.\language-studio.ps1 start -Dev       # + Vite em http://127.0.0.1:5173 (hot reload)
.\language-studio.ps1 test             # pytest + vitest
.\language-studio.ps1 test -RealModels # valida modelos reais
```

Se a política de execução bloquear o script: `powershell -ExecutionPolicy Bypass -File .\language-studio.ps1 setup`.

## Configuração

Variáveis `LS_*` ou `backend/.env` (ver `app/config/settings.py`). Exemplos:

```
LS_LLM_MODEL=qwen3.5:9b
LS_STT_MODEL=small
LS_STT_DEVICE=cuda
```

## Convenções

- Commits pequenos no formato `tipo(âmbito): descrição` (ver master prompt, secção 30).
- `ruff check` e `ruff format` no backend; `npm run typecheck` no frontend.
- Novas tabelas só por migração Alembic (`backend/migrations/versions`).
- Nunca commitar modelos, bases de dados, gravações ou `reports/benchmarks/*.json` com dados pessoais.
