# Requisitos

A especificação completa é o "Master Development Prompt" do Vitor (mensagem inicial do projeto, 2026-12-17).
Resumo dos requisitos não negociáveis e onde são garantidos:

| Requisito | Onde |
|---|---|
| Execução local, sem APIs pagas nem chaves | ADR-003/004/005/011; nenhum SDK cloud nas dependências |
| Funciona offline após instalação | Providers só usam ficheiros locais e 127.0.0.1; validação offline pendente (Fase 15) |
| Sem telemetria | Nenhum código de telemetria; `logging` local sem conteúdo de mensagens |
| Downloads só explícitos, com tamanho/origem/licença | `scripts/download_models.py`, `language-studio.ps1 models` |
| Model-agnostic | Contratos em `providers/base.py` |
| Multilingue desde a conceção | `language_packs/`, `languages/registry.py`, i18n pt-PT/en no frontend |
| Não fingir capacidades | `health()` real; registry distingue texto/voz/pronúncia/currículo |
| Backend só em localhost por defeito | `Settings.host`, `TrustedHostMiddleware`, CORS |
| Não inventar resultados | Relatórios de fase marcam explicitamente o que é `IMPLEMENTED_UNVERIFIED` |

Roadmap por fases: `ROADMAP.md`.
