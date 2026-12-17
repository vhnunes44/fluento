# Problemas conhecidos

| # | Descrição | Impacto | Estado |
|---|---|---|---|
| 1 | Modelos reais (Ollama, Whisper, Piper) não testados | Quality gates 2 e 3 por cumprir | Aberto — exige PC |
| 2 | Scripts PowerShell testados só em pwsh 7 (Linux) | Possíveis diferenças em Windows PowerShell 5.1 | Aberto |
| 3 | Fixtures de áudio são fala sintética (espeak-ng) | Não representam voz humana nem ruído real | Aberto — gravar fixtures reais com consentimento |
| 4 | Barge-in por voz não implementado; interrupção é por botão/PTT | Conversa menos natural | Planeado (Fase 12) |
| 5 | Deteção de fim de fala no browser por energia RMS | Sensível a ruído de fundo | Aberto (servidor confirma com Silero) |
| 6 | Safari/iOS: AudioContext precisa de gesto; microfone exige HTTPS fora de localhost | iPhone ainda não suportado | Planeado (Fase 13) |
| 7 | Fontes "Inter"/"Fraunces" não são incluídas; usa fontes do sistema | Só visual | Aceite por agora (offline) |
| 8 | Teste de UI de ponta a ponta feito com servidor Ollama simulado | Prova o fluxo da UI, não o modelo | Aceite; não conta como validação |
