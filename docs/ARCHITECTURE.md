# Arquitetura

## Visão geral

```text
Browser (React/Vite, PWA futura)
   │  HTTP JSON + Server-Sent Events (127.0.0.1:8765)
FastAPI ─ api/routes ─────────────── system.py (estado, idiomas, vozes, modelos)
   │                                 sessions.py (sessões, turnos de texto e voz)
application/
   ├─ conversation.py   ConversationService: orquestra VAD → STT → LLM (stream) → TTS por frase,
   │                    mede latências, persiste mensagens e eventos
   ├─ container.py      composição dos providers a partir da configuração
   └─ prompts.py        prompts versionados (prompts/agents/...)
sessions/   state_machine.py (estados do requisito 9.3), chunker.py (frases para TTS incremental)
languages/  registry.py  (language_packs/*.json + capacidades reais em runtime)
providers/  base.py (contratos) · llm/ollama.py · stt/faster_whisper.py · tts/piper.py · vad/silero.py
audio/      decoding.py (WAV/PyAV, limites, reamostragem 16 kHz)
infrastructure/ db.py · models.py · migrate.py (Alembic) · seed.py · logging.py
   │
SQLite (data/database) · modelos em models/ · Ollama local (127.0.0.1:11434)
```

## Turno de voz (Marco 1)

```text
[browser] push-to-talk ou fim de fala detetado → POST /api/sessions/{id}/voice-turn (webm/opus ou mp4)
[server]  decode (PyAV) → Silero VAD (recorta silêncio; sem fala → no_speech)
          → faster-whisper (idioma da sessão) → evento transcript
          → Ollama stream → eventos token
             └─ SentenceChunker: cada frase completa → Piper → evento audio (WAV)
          → evento metrics (vad, stt, ttft, tokens/s, 1.º áudio, total) → done
[browser] fila de reprodução; "Interromper" aborta o pedido e esvazia a fila
```

## Dados

Tabelas (migração `0001`): `users`, `language_profiles`, `teachers`, `sessions`, `messages`
(com `original_transcript` e `audio_path`), `session_events` (estado, latência, erro),
`model_configurations`, `application_settings`. As restantes entidades do requisito 22 entram
com as fases que as usam. Áudio não é guardado na base de dados.

## Pontos de extensão

- Novo runtime LLM: implementar `LLMProvider` e registá-lo em `container.py`.
- Novo idioma: acrescentar `language_packs/<código>.json`; as capacidades de voz aparecem quando houver modelos.
- Novo agente: `prompts/agents/<agente>/v1.md` + serviço em `application/`.
