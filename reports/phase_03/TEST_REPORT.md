# Fase 3 — Voice Engine

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-18

## PC Windows do utilizador (2026-12-18)

Windows 11 Home 10.0.26300, Windows PowerShell 5.1, Python 3.12.10, faster-whisper 1.2.1
(CTranslate2 4.9.3), piper-tts 1.9.2, onnxruntime 1.32.0. Modelos: Whisper `small`, Piper
`es_ES-davefx-medium` e `en_GB-alba-medium`, Ollama `qwen3.5:9b-q4_K_M`.

`.\language-studio.ps1 test -RealModels` → **6 passed**:

| Teste | Resultado |
|---|---|
| `test_llm_answers_in_language[es]` | PASSED |
| `test_llm_answers_in_language[en]` | PASSED |
| `test_whisper_transcribes_fixture[es_hola.wav]` | PASSED |
| `test_whisper_transcribes_fixture[en_hello.wav]` | PASSED |
| `test_piper_synthesizes[es_ES]` | PASSED |
| `test_piper_synthesizes[en_GB]` | PASSED |

Testes sem modelos: backend **51 passed** (inclui novos testes do fallback CPU do Whisper e da
margem do VAD). Frontend vitest não arranca com Node 22.14 (ver KNOWN_ISSUES).

Bugs encontrados no PC e corrigidos (com testes):

1. Whisper com `device=auto` escolhia CUDA sem cuBLAS 12 → falhava na 1.ª transcrição (e bloqueava
   numa thread). Agora verifica as DLLs e usa CPU int8 (`d86f959`, `d61901b`).
2. O recorte rente aos limites do VAD degradava a transcrição es → margem de 1,0 s (`f35258c`).

Não testado: microfone real no browser, conversa automática, offline.

## Ambiente cloud (2026-12-17, histórico)

Silero VAD real, PyAV, pipeline pela API com STT/TTS fakes; 45 passed backend, 6 passed frontend.
