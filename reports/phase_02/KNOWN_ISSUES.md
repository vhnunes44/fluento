# Fase 2 — Local AI Engine

**Estado:** `VALIDATED` · 2026-12-18

- Model Manager (UI de download/remoção) fica para a Fase 4; por agora via `language-studio.ps1 models`
- Sem recuperação de JSON inválido ainda (não há saídas estruturadas em uso)
- O professor ainda não corrige o erro do aluno de forma explícita (Fase 6)
- Testes do frontend não correm com Node 22.14 no PC: é preciso Node ≥ 22.22.2 (ou 24.15+)
- `qwen3.5:4b`/`2b` não medidos; default passou a `qwen3.5:9b-q4_K_M` (perfil balanced)
