# Fase 3 — Voice Engine

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-18

PC alvo: i5-14600KF, 31,8 GB RAM, RTX 4070 SUPER 12 GB (perfil `balanced`), Windows 11.
LLM `qwen3.5:9b-q4_K_M` na GPU (Ollama 0.40.22); STT Whisper `small` em **CPU int8**
(cuBLAS 12/cuDNN 9 não instalados, ver KNOWN_ISSUES); TTS Piper `medium` em CPU; Silero VAD.
Comando: `backend\.venv\Scripts\python benchmarks\voice_pipeline.py --lang <tag>` (3 execuções;
a 1.ª inclui carregamento do Whisper e da voz). Valores após a correção da margem do VAD (commit f35258c).

| Métrica (mediana, ms) | es-ES | en-GB |
|---|---|---|
| Duração do áudio de entrada | 5232 | 5905 |
| vad_ms | 6,7 | 8,4 |
| stt_ms | 1158,4 | 1101,5 |
| llm_ttft_ms | 227,6 | 213,8 |
| tokens/s | 77,8 | 79,1 |
| tts_first_chunk_ms | 29,0 | 25,6 |
| **time_to_first_audio_ms** | **1541,4** | **1400,3** |
| total_ms | 1899,4 | 1699,2 |

1.ª execução (fria): tempo até ao primeiro áudio 2798,5 ms (es) e 2572,8 ms (en); `stt_ms` ≈ 1,8 s
e `tts_first_chunk_ms` ≈ 0,4 s por carregamento dos modelos.

O STT em CPU é ~75–80 % do tempo até ao primeiro áudio. Medido à parte: ~1 s de STT para 3–6 s de
áudio, independentemente do recorte.

Transcrições: es "Hola, me llamo Vito y soy de Portugal." (correta); en "Hello, my name is Vita
and I am from Portugal." (nome trocado, Vitor → Vita, igual com áudio completo).

Respostas (exemplos): es "¡Hola Vito! Es un placer conocerte. ¿Cómo estás hoy?";
en "Hello Vita! It is lovely to meet you. You are doing very well. What would you like to talk about today?".
Uma resposta es inventou uma correção sem erro a corrigir ("En España decimos "Portugal", pero tu
frase es correcta") — qualidade pedagógica a trabalhar na Fase 6.
