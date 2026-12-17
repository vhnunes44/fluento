# Registo de decisões de arquitetura (ADR)

Formato: contexto → decisão → consequências. Estado: Aceite / Proposto / Substituído.

## ADR-001 Monólito modular (Aceite)
Aplicação pessoal, uma máquina. Um único processo FastAPI com módulos separados (api, application, providers, sessions, languages, audio, infrastructure). Sem microserviços. O frontend compilado é servido pelo próprio backend (uma porta: 8765).

## ADR-002 Providers por contrato e capacidades declaradas (Aceite)
`app/providers/base.py` define `LLMProvider`, `STTProvider`, `TTSProvider`, `VADProvider`. Cada provider declara `Capabilities` e expõe `health()` com estado real (`available`, `not_installed`, `unreachable`, `error`). A UI e o registry de idiomas usam estes estados; nunca assumem suporte. Restantes contratos do requisito 5 (Pronunciation, Translation, Embedding, repositórios) entram nas fases que os usam.

## ADR-003 Ollama como runtime LLM principal (Aceite, por validar)
Instalação simples no Windows, API REST local, streaming, `format` com JSON schema, gestão de modelos (`pull`, `keep_alive`). llama.cpp fica como alternativa futura atrás do mesmo contrato. `think=false` por defeito para reduzir latência em conversação.

## ADR-004 faster-whisper para STT (Aceite, por validar)
Maduro, MIT, CPU (int8) e NVIDIA (CUDA 12/cuDNN 9). Modelos nunca descarregados implicitamente (`local_files_only=True`); download explícito via `language-studio.ps1 models`.

## ADR-005 Piper como TTS por defeito (Aceite, por validar)
Kokoro tem melhor qualidade em inglês mas não suporta alemão nem português europeu. Piper tem vozes para todos os idiomas prioritários e pt-PT, corre em CPU (ONNX) e permite síntese por frase. O motor é GPL-3.0 (aceitável para uso pessoal, ver `LICENSES.md`); cada voz tem licença própria.

## ADR-006 Silero VAD via ONNX do faster-whisper (Aceite)
Evita PyTorch (centenas de MB). `EnergyVAD` é o fallback declarado quando faster-whisper não está instalado. No browser, deteção simples de fim de fala por energia; o servidor confirma com Silero e recorta silêncio.

## ADR-007 HTTP + SSE em vez de WebSocket/WebRTC no Marco 1 (Aceite)
Cada turno de voz é um POST com o áudio gravado; a resposta é um stream SSE com eventos `state`, `transcript`, `token`, `audio` (WAV por frase), `metrics`, `done`. O TTS sintetiza cada frase assim que o LLM a completa, pelo que o primeiro áudio chega antes do fim da geração (streaming de áudio por frase, não por amostra). Interrupção = abortar o pedido + parar a fila de reprodução. WebSocket full-duplex e barge-in natural ficam para a Fase 12. Pipecat foi considerado e adiado: acrescenta complexidade sem benefício enquanto o pipeline é turn-based.

## ADR-008 Controlo de captura contra eco (Aceite)
No modo automático o microfone só grava no estado `LISTENING`; durante `THINKING`/`ASSISTANT_SPEAKING` não há captura. `echoCancellation` do browser ativo. Barge-in por voz fica para a Fase 12; por agora há botão "Interromper" e push-to-talk interrompe a reprodução.

## ADR-009 Descodificação de áudio com PyAV direto (Aceite)
`faster_whisper.audio.decode_audio` 1.2.1 falha com PyAV ≥ 17 (`metadata_errors`). Implementação própria em `app/audio/decoding.py` com limites de tamanho e duração.

## ADR-010 Prompts versionados em ficheiros (Aceite)
`prompts/agents/<agente>/v<N>.md` com front matter (id, versão, variáveis). Render falha se faltar uma variável. Testado.

## ADR-011 Sem downloads implícitos e sem fallback cloud (Aceite)
Nenhum provider descarrega modelos ou contacta serviços externos. Falhas são reportadas ao utilizador (evento `error`, estado `unreachable`).

## ADR-012 Rede: só localhost por defeito (Aceite)
Uvicorn em 127.0.0.1, `TrustedHostMiddleware` (localhost) e CORS restrito ao Vite local. Acesso LAN/iPhone com HTTPS e autenticação é a Fase 13.
