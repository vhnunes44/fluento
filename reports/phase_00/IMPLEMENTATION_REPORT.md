# Fase 0 — Discovery e prova de viabilidade

**Estado:** `PARTIALLY_VALIDATED` · 2026-12-17

## Trabalho realizado

- `scripts/hardware-discovery.ps1` (CPU, RAM, GPU com VRAM real via registo, nvidia-smi/CUDA, disco, Python, Node, Git, Ollama, FFmpeg, áudio) → `reports/hardware.json` + `docs/HARDWARE_REPORT.md`; classificação em 4 perfis
- `scripts/download_models.py`: catálogo com tamanho, origem e licença; download só com `--yes`
- Verificação de versões e licenças (PyPI, npm, ollama.com, GitHub) → `docs/TECHNOLOGY_STACK.md`, `docs/LICENSES.md`
- Seleção preliminar: Qwen3.5 2b/4b/9b via Ollama, Whisper small, Piper (Kokoro excluído por não ter alemão nem pt-PT)
- `docs/ARCHITECTURE.md`, `docs/ARCHITECTURE_DECISIONS.md` (12 ADR), `docs/FEASIBILITY_REPORT.md`, `docs/ROADMAP.md`

## Ficheiros criados

- `scripts/hardware-discovery.ps1`
- `scripts/download_models.py`
- `docs/*`

Ficheiros alterados: nenhum (repositório estava vazio).

Decisões técnicas: ver `docs/ARCHITECTURE_DECISIONS.md`.
