# Language Studio

Aplicação pessoal para aprender idiomas com um professor virtual que corre **no teu computador**:
modelos de IA locais, sem APIs pagas, sem subscrições, sem enviar a tua voz para lado nenhum.

> Estado: **Marco 1 — Validação tecnológica** (Fases 0–3). O código da conversa por texto e por voz
> está pronto e testado com providers de teste; a validação com modelos reais no PC Windows está pendente.
> Ver [docs/PROJECT_STATE.md](docs/PROJECT_STATE.md).

## Início rápido (Windows)

```powershell
git clone https://github.com/vhnunes44/fluento.git
cd fluento
.\language-studio.ps1 doctor           # diagnóstico do hardware → docs/HARDWARE_REPORT.md
.\language-studio.ps1 setup -Voice     # instala dependências (idempotente)
.\language-studio.ps1 models           # mostra modelos disponíveis, tamanhos e licenças
.\language-studio.ps1 models -Download ollama:qwen3.5:4b,whisper:small,piper:es_ES-davefx-medium,piper:en_GB-alba-medium -Yes
.\language-studio.ps1 start            # abre http://127.0.0.1:8765
```

Requer Python 3.11–3.13, Node.js LTS e [Ollama](https://ollama.com/download/windows).

## Componentes

| | |
|---|---|
| Backend | FastAPI + SQLite (SQLAlchemy/Alembic) |
| Frontend | React + TypeScript + Vite + Tailwind |
| LLM | Ollama (Qwen3.5 recomendado; trocável) |
| Voz | faster-whisper (STT), Piper (TTS), Silero VAD |

## Documentação

- [Arquitetura](docs/ARCHITECTURE.md) · [Decisões](docs/ARCHITECTURE_DECISIONS.md) · [Stack](docs/TECHNOLOGY_STACK.md)
- [Viabilidade](docs/FEASIBILITY_REPORT.md) · [Roadmap](docs/ROADMAP.md) · [Estado](docs/PROJECT_STATE.md)
- [Guia de desenvolvimento](docs/DEVELOPMENT_GUIDE.md) · [Manual](docs/USER_GUIDE.md)
- [Segurança](docs/SECURITY.md) · [Privacidade](docs/PRIVACY.md) · [Licenças](docs/LICENSES.md)
