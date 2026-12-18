# Fase 3 — Voice Engine

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-18

- Whisper corre em CPU int8 no PC: faltam `cublas64_12.dll`/`cudnn64_9.dll` (sem CUDA Toolkit).
  Instalar os runtimes (ex.: `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12` no venv, sem admin)
  deverá reduzir o `stt_ms` (~1,1 s); por medir
- Bug encontrado e contornado: faster-whisper 1.2.1 + PyAV 19 falha a descodificar (`metadata_errors`); descodificação própria (ADR-009)
- Fixtures sintéticas (espeak-ng), não voz humana; en transcreve "Vitor" como "Vita"
- Teste manual com microfone real e teste offline pendentes
- Barge-in por voz adiado para a Fase 12
- Voz `en_GB-alba-medium` é CC BY 4.0: exige atribuição (ver docs/LICENSES.md)
