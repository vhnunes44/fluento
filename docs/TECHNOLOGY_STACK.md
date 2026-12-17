# Stack tecnológica (Marco 1)

Verificada em 2026-12-17 contra PyPI, npm e documentação oficial. Versões mínimas em `backend/pyproject.toml` e `frontend/package.json`.

| Componente | Escolha | Versão verificada | Licença | Estado | Notas |
|---|---|---|---|---|---|
| Backend | Python + FastAPI + Uvicorn | FastAPI 0.168 | MIT / BSD | Em uso | Monólito modular |
| Base de dados | SQLite (WAL) | — | Domínio público | Em uso | `data/database/language_studio.db` |
| ORM / migrações | SQLAlchemy 2 + Alembic | 2.0 / 1.x | MIT | Em uso | Migrações aplicadas no arranque |
| Frontend | React 19 + TypeScript 5.9 + Vite 8 | 19.3 / 5.9 / 8.4 | MIT | Em uso | TS 7 (nativo) evitado por ser muito recente |
| UI | Tailwind CSS 4 | 4.3 | MIT | Em uso | Sem biblioteca de componentes por agora |
| LLM runtime | Ollama | a confirmar no PC | MIT | Código pronto, **não validado** | API REST local, streaming NDJSON |
| LLM runtime alternativo | llama.cpp (`llama-server`) | — | MIT | Adiado | O contrato `LLMProvider` permite adicioná-lo |
| LLM candidato principal | Qwen3.5 (2b / 4b / 9b) via Ollama | tags confirmadas em ollama.com | Apache-2.0 | **Não testado** | 9b Q4_K_M: 6.6–7.6 GB (a página dá os dois valores) |
| STT | faster-whisper (CTranslate2) | 1.2.1 | MIT | Código pronto, **não validado com modelo** | `local_files_only=True`; GPU exige CUDA 12 + cuDNN 9 |
| VAD | Silero VAD v6 (ONNX incluído no faster-whisper) | 6 | MIT | **Validado** com fixtures sintéticas | Evita instalar PyTorch |
| TTS | Piper (`piper-tts`) | 1.9.2 | GPL-3.0 (motor); vozes com licença própria | Código pronto, **não validado com voz** | Cobre en, es-ES, fr, it, de, pt-PT |
| TTS alternativo | Kokoro-82M | — | Apache-2.0 | Adiado | Não suporta alemão nem pt-PT |
| Descodificação de áudio | PyAV (`av`) | 19.1 | BSD | Em uso, testado | Não usar `faster_whisper.audio` (incompatível com av ≥ 17) |
| Transporte | HTTP + Server-Sent Events | — | — | Em uso | WebSocket/WebRTC adiados para a Fase 12 |
| Repetição espaçada | FSRS (`fsrs`) | 6.3.4 | MIT | Fase 9 | |
| Testes | pytest, Vitest, Playwright | 8 / 5 / pré-instalado | MIT / Apache-2.0 | pytest e Vitest em uso | |
| Scripts | PowerShell (5.1 e 7) | — | — | Em uso | Testado em pwsh 7 (Linux); 5.1 por validar no PC |

Fontes: [faster-whisper README](https://github.com/SYSTRAN/faster-whisper), [piper1-gpl](https://github.com/OHF-Voice/piper1-gpl), [vozes Piper](https://github.com/rhasspy/piper/blob/master/VOICES.md), [Ollama qwen3.5](https://ollama.com/library/qwen3.5:9b), [Kokoro idiomas](https://deepwiki.com/hexgrad/kokoro/4-languages-and-voices).
