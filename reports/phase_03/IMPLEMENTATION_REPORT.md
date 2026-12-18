# Fase 3 — Voice Engine

**Estado:** `IMPLEMENTED_UNVERIFIED` · 2026-12-17

## Trabalho realizado

- Browser: MediaRecorder com echoCancellation/noiseSuppression; push-to-talk (rato/toque/espaço); modo automático com deteção de fim de fala por energia; sem captura enquanto o professor fala
- Servidor: descodificação PyAV (webm/opus, mp4, WAV) com limites; Silero VAD recorta silêncio e rejeita áudio sem fala
- `FasterWhisperProvider` (idioma da sessão, deteção de idioma, sem downloads implícitos)
- `PiperProvider` com síntese por frase; `SentenceChunker` envia cada frase ao TTS assim que o LLM a completa
- Máquina de estados explícita (IDLE…COMPLETED) com transições validadas
- Métricas por turno: vad_ms, stt_ms, llm_ttft_ms, tokens/s, tts_first_chunk_ms, time_to_first_audio_ms, total_ms (persistidas em session_events e mostradas na UI)
- Interromper (aborta pedido + esvazia fila), Repetir, Velocidade, ocultar transcrição
- `benchmarks/voice_pipeline.py`

## Ficheiros criados

- `backend/app/audio/decoding.py`
- `backend/app/providers/{stt,tts,vad}`
- `backend/app/sessions/*`
- `backend/app/application/conversation.py`
- `frontend/src/services/audio.ts`
- `frontend/src/features/conversation/*`
- `benchmarks/voice_pipeline.py`

Ficheiros alterados: nenhum (repositório estava vazio).

Decisões técnicas: ver `docs/ARCHITECTURE_DECISIONS.md`.
