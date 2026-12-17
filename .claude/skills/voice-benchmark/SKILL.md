---
name: voice-benchmark
description: Medir a latência real do pipeline de voz (VAD, STT, LLM, TTS) no PC do utilizador.
---
1. `.\language-studio.ps1 doctor`: STT, TTS e LLM devem estar `available`.
2. `.\language-studio.ps1 benchmark -Lang es-ES` e `-Lang en-GB` (3 repetições; a 1.ª inclui carregamento).
3. Reportar mediana de: stt_ms, llm_ttft_ms, tts_first_chunk_ms, time_to_first_audio_ms, total_ms.
4. Repetir com Wi-Fi desligado para o teste offline.
5. Não confundir streaming de texto com áudio: o que conta para a experiência é time_to_first_audio_ms.
