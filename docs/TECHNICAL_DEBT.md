# Dívida técnica

- Testes E2E com Playwright ainda não estão no repositório (feito apenas um teste manual automatizado durante o desenvolvimento).
- `ConversationService` mistura orquestração de voz e de texto; separar em `VoiceOrchestrator` quando entrar WebSocket (Fase 12).
- Nível CEFR da sessão guardado num evento `config`; passará para `language_profiles` na Fase 4.
- Perfil de utilizador único criado por seed; onboarding na Fase 4.
- Skills de desenvolvimento: criadas 4 de 10 previstas (ver `.claude/skills/`).
- Áudio do utilizador não é guardado (`audio_path` vazio); política de retenção na Fase 10.
- Sem lockfile Python (só versões mínimas); considerar `uv lock` quando o setup no Windows estiver validado.
