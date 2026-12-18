# Roadmap

| Marco | Fases | Objetivo | Estado |
|---|---|---|---|
| 1 Validação tecnológica | 0–3 | Hardware, arquitetura, modelos locais, voz | IN_PROGRESS (código pronto; validação no PC pendente) |
| 2 Alternativa funcional à Praktika | 4–6 | UI, idiomas, professores, conversação, roleplay, correções | NOT_STARTED |
| 3 Plataforma de aprendizagem | 7–9 | Aulas, memória, vocabulário, FSRS | NOT_STARTED |
| 4 Inteligência pedagógica avançada | 10–12 | Pronúncia, avaliação, adaptação, voz otimizada | NOT_STARTED |
| 5 Multiplataforma | 13–14 | iPhone/PWA, avatares | NOT_STARTED |
| 6 Produto final | 15 | Hardening, documentação | NOT_STARTED |

## Fases do Marco 1

| Fase | Quality gate | Estado |
|---|---|---|
| 0 Discovery | Hardware identificado, arquitetura documentada, ≥1 configuração compatível | PARTIALLY_VALIDATED: arquitetura feita; hardware do PC por correr |
| 1 Foundation | App inicia, comunica com backend, persiste dados reais | PARTIALLY_VALIDATED: validado em Linux/cloud; Windows por validar |
| 2 Local AI Engine | Comunicação real com LLM local em espanhol e inglês | IMPLEMENTED_UNVERIFIED |
| 3 Voice Engine | Conversa por voz real, offline, em ≥2 idiomas | IMPLEMENTED_UNVERIFIED (VAD validado) |

## Passos no PC para fechar o Marco 1

1. `.\language-studio.ps1 doctor` → gera `docs/HARDWARE_REPORT.md` e `reports/hardware.json`.
2. Instalar Ollama; `.\language-studio.ps1 models -Download ollama:qwen3.5:4b -Yes` (e 9b se o perfil o permitir).
3. `.\language-studio.ps1 setup -Voice`; `.\language-studio.ps1 models -Download whisper:small,piper:es_ES-davefx-medium,piper:en_GB-alba-medium -Yes`.
4. `.\language-studio.ps1 test -RealModels` (quality gates 2 e 3).
5. `.\language-studio.ps1 benchmark` → `reports/benchmarks/*.json`; atualizar `FEASIBILITY_REPORT.md` com valores medidos.
6. Teste manual: conversa por voz em espanhol e inglês, com Wi-Fi desligado.
