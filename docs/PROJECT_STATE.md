# Estado do projeto

_Atualizado: 2026-12-17_

- **Marco atual:** 1 — Validação tecnológica (Fases 0–3)
- **Fase atual:** 3 (código), à espera de validação no PC Windows para as Fases 0, 2 e 3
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
- Testes: 45 backend (pytest) + 6 frontend (Vitest) a passar; 6 testes `real_models` por correr.

## Pendente (exige o PC do utilizador)

- Correr `doctor` → relatório de hardware real.
- Instalar Ollama e modelos; correr `test -RealModels` e `benchmark`.
- Validar scripts em Windows PowerShell 5.1.
- Teste manual de voz no browser (microfone real) e offline.

## Bloqueios

- O ambiente cloud não acede a huggingface.co nem ao registo do Ollama: impossível validar modelos reais fora do PC.

## Próxima tarefa

Executar os passos de `ROADMAP.md` › "Passos no PC" e registar resultados em `reports/phase_02` e `reports/phase_03`.
