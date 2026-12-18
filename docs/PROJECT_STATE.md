# Estado do projeto

_Atualizado: 2026-12-18_

- **Marco atual:** 1 — Validação tecnológica (Fases 0–3)
- **Fase atual:** 3 — validada no PC Windows exceto microfone real e offline (Fase 2 `VALIDATED`, Fase 3 `PARTIALLY_VALIDATED`)
- **Branch:** `claude/project-thread-2dwypc` (PR aberto, sem merge)

## Concluído (verificado no ambiente de desenvolvimento cloud, Linux, sem GPU)

- Estrutura do repositório, backend FastAPI, SQLite + Alembic, frontend React/Vite/Tailwind.
- Providers: Ollama (LLM), faster-whisper (STT), Piper (TTS), Silero VAD, EnergyVAD (fallback).
- Registry de idiomas (en, es, fr, it, de prioritários; pt preparado), variantes regionais.
- Máquina de estados da sessão; serviço de conversação com streaming e TTS por frase; métricas de latência persistidas.
- API: estado, idiomas, vozes, professores, sessões, turnos de texto e de voz (SSE).
- UI: escolha de idioma/nível/professor, chat de texto em streaming, push-to-talk, conversa automática,
  interromper, repetir, velocidade, ocultar transcrição, painel de estado dos modelos, pt-PT/en, modo escuro.
- Scripts: `language-studio.ps1` (setup, doctor, start, stop, status, restart, test, benchmark, models, backup, restore), `scripts/hardware-discovery.ps1`, `scripts/download_models.py`, benchmarks.
- Testes: 64 backend (pytest), 9 `real_models` e 6 frontend (Vitest, Node 26) a passar no PC.

## Validado no PC do utilizador (2026-12-18)

- `doctor` → perfil `balanced` (`docs/HARDWARE_REPORT.md`, `reports/hardware.json`).
- `setup -Voice` em Windows PowerShell 5.1 (após correções: aspas em `python -c`, listas `-Download a,b`).
- Modelos: Ollama `qwen3.5:9b-q4_K_M` (default), Whisper `small`, Piper `es_ES-davefx-medium` (CC0) e `en_GB-alba-medium` (CC BY 4.0).
- `test -RealModels` 6/6; benchmarks LLM (en/es/fr/it/de) e voz (es-ES, en-GB): ver `reports/phase_02` e `reports/phase_03`.
- Corrigidos: Whisper a escolher CUDA sem cuBLAS 12 (agora CPU int8); recorte do VAD sem margem (agora 1,0 s).
- Feedback do teste com microfone (2026-12-18): o STT forçado ao idioma alvo "traduzia" o português → agora deteta es/pt (`LS_STT_DETECT_NATIVE`, +0,9 s em CPU); prompt de conversação v2 corrige 1 erro por turno e trata frases em português.
- Professor es-ES: **Mateo** (antes "Lucía"), voz `es_ES-sharvard-medium#M` — escolhidos pelo utilizador após comparar davefx e sharvard F/M (CC BY 3.0). A seed atualiza o registo existente (mesmo id). Nota: o cenário de referência do master prompt/requisitos menciona "Lucía"; não foi reescrito, vale como exemplo — o professor atual chama-se Mateo.

## Pendente

- Teste manual de voz no browser (microfone real) e teste offline.
- Whisper em GPU: instalar runtimes cuBLAS 12/cuDNN 9 e medir.

## Bloqueios

- O ambiente cloud não acede a huggingface.co nem ao registo do Ollama: impossível validar modelos reais fora do PC.

## Próxima tarefa

Teste manual com microfone (es/en) e offline para fechar a Fase 3; depois Fase 4.
