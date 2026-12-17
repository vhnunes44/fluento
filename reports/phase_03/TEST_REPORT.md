# Fase 3 — Voice Engine

**Estado:** `IMPLEMENTED_UNVERIFIED` · 2026-12-17

Ambiente: Ambiente de desenvolvimento cloud (Ubuntu 24.04, 4 vCPU, 16 GB RAM, sem GPU, sem acesso a huggingface.co nem ao registo Ollama). **Não é o PC do utilizador.**

## Testes executados

- Silero VAD **real** (ONNX) e EnergyVAD com fixtures de fala sintética (espeak-ng, es/en) e silêncio
- Descodificação webm/opus real via PyAV
- Turno de voz completo pela API com VAD real + STT/TTS fakes: ordem dos eventos, métricas presentes, silêncio recortado, transcrição original guardada
- Máquina de estados: 6 testes
- Testes reais de Whisper (es, en) e Piper (es_ES, en_GB) escritos, **não executados**

Comandos: `cd backend && python -m pytest -q` → 45 passed, 6 deselected (real_models); `cd frontend && npx vitest run` → 6 passed.
