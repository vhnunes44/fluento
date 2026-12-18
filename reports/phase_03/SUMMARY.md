# Fase 3 — Voice Engine

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-18

## Objetivos

- Captura de áudio
- Faster-Whisper
- TTS local
- VAD
- Push-to-talk
- Conversação automática básica
- Reprodução
- Métricas de latência

## Resultado

- Browser: MediaRecorder com echoCancellation/noiseSuppression; push-to-talk (rato/toque/espaço); modo automático com deteção de fim de fala por energia; sem captura enquanto o professor fala
- Servidor: descodificação PyAV (webm/opus, mp4, WAV) com limites; Silero VAD recorta silêncio e rejeita áudio sem fala
- `FasterWhisperProvider` (idioma da sessão, deteção de idioma, sem downloads implícitos)
- `PiperProvider` com síntese por frase; `SentenceChunker` envia cada frase ao TTS assim que o LLM a completa
- Máquina de estados explícita (IDLE…COMPLETED) com transições validadas
- Métricas por turno: vad_ms, stt_ms, llm_ttft_ms, tokens/s, tts_first_chunk_ms, time_to_first_audio_ms, total_ms (persistidas em session_events e mostradas na UI)
- Interromper (aborta pedido + esvazia fila), Repetir, Velocidade, ocultar transcrição
- `benchmarks/voice_pipeline.py`

## Próximos passos

- Feito no PC: setup -Voice, whisper:small + vozes es_ES/en_GB, test -RealModels 6/6, benchmarks es-ES/en-GB (ver PERFORMANCE_REPORT)
- Falta: conversa manual com microfone, teste offline, Whisper em GPU (runtimes CUDA)
