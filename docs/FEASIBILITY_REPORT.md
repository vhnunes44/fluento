# Relatório de viabilidade

**Estado: PARTIALLY_VALIDATED.** O perfil `balanced` foi medido no PC do utilizador em 2026-12-18
(i5-14600KF, 31,8 GB RAM, RTX 4070 SUPER 12 GB). Os outros perfis continuam teóricos, baseados em
documentação oficial. Números completos em `reports/phase_02` e `reports/phase_03`.

## Perfis de execução

A classificação é automática (`scripts/hardware-discovery.ps1`):

| Perfil | Critério |
|---|---|
| `high_performance` | GPU NVIDIA ≥ 16 GB VRAM e RAM ≥ 32 GB |
| `balanced` | GPU NVIDIA ≥ 8 GB VRAM e RAM ≥ 16 GB |
| `low_resource` | GPU NVIDIA 4–8 GB, ou sem GPU utilizável e RAM < 16 GB |
| `cpu_only` | Sem GPU NVIDIA utilizável e RAM ≥ 16 GB |

GPUs AMD/Intel: o Ollama pode acelerar algumas (ROCm/Vulkan), mas isso só é considerado depois de
medido. Não se assume GPU NVIDIA.

## Configuração recomendada por perfil (a confirmar por benchmark)

| | CPU Only | Low Resource | Balanced | High Performance |
|---|---|---|---|---|
| LLM | qwen3.5:4b (Q4_K_M) | qwen3.5:2b | qwen3.5:9b (Q4_K_M) se VRAM ≥ 10 GB, senão 4b | qwen3.5:9b; avaliar 27b e gpt-oss:20b |
| STT | Whisper `small` int8 (CPU) | Whisper `base`/`small` int8 | Whisper `small`/`medium` (GPU, float16) | Whisper `large-v3-turbo` (GPU) |
| TTS | Piper `medium` (CPU) | Piper `low`/`medium` | Piper `medium` | Piper `medium`/`high` |
| VAD | Silero (CPU) | Silero | Silero | Silero |
| Contexto LLM | 4096 | 2048–4096 | 8192 | 16384 |
| Disco (modelos) | ~5 GB | ~3–4 GB | ~9–10 GB | 10–25 GB |
| Execução simultânea | Tudo em RAM; LLM e STT competem pela CPU | Descarregar LLM entre turnos pode ser necessário | LLM na GPU, STT na GPU ou CPU | Tudo na GPU |
| Limitações previsíveis | Latência de voz de vários segundos | Qualidade pedagógica limitada no modelo 2b | 9b ocupa quase toda a VRAM de 8 GB | — |
| Latência medida | por medir | por medir | 1,4–1,5 s até ao 1.º áudio (mediana, Whisper em CPU; ver abaixo) | por medir |

Tamanhos: Qwen3.5 9b Q4_K_M 6.6–7.6 GB segundo ollama.com (a página mostra os dois valores);
tamanhos de 2b/4b por confirmar no `ollama pull`; Whisper small ≈ 0.5 GB; voz Piper medium ≈ 60 MB.
Os requisitos de RAM/VRAM acima são estimativas a partir destes tamanhos, não medições.

## Medições no PC alvo (perfil balanced, 2026-12-18)

- LLM `qwen3.5:9b-q4_K_M` (default atual), na GPU: TTFT mediana 195 ms, 80 tokens/s, resposta curta
  completa em ~450 ms (en/es/fr/it/de, 10 execuções).
- Voz (VAD → STT → LLM → TTS), mediana de 3 execuções: tempo até ao 1.º áudio 1541 ms (es-ES) e
  1400 ms (en-GB); total 1,7–1,9 s. Primeira execução (modelos a frio) ~2,6–2,8 s.
- **STT:** Whisper `small` ficou em **CPU int8**, não em GPU: o CTranslate2 precisa de cuBLAS 12 e
  cuDNN 9, que não estão instalados (não há CUDA Toolkit, `nvcc` ausente). O `device=auto` deteta
  isso e usa CPU. O STT (~1,1 s) é ~75–80 % do tempo até ao 1.º áudio: é a próxima otimização.
- TTS Piper `medium`: 1.º bloco em 25–30 ms depois de carregada a voz.
- Não medidos: `qwen3.5:4b`/`2b`, Whisper `medium`/`large-v3-turbo`, outros perfis, modo offline.

## Critérios de qualidade para escolher o LLM

O benchmark `benchmarks/llm_multilingual.py` mede TTFT, tokens/s e duração em en/es/fr/it/de e
guarda as respostas a uma frase com erro típico ("yo tengo de Portugal"). A qualidade pedagógica
(idioma correto, comprimento, correção por reformulação, pergunta final) é avaliada por leitura
humana nesta fase; a avaliação automática estruturada entra com o Correction Engine (Fase 6).

## Conclusão provisória

Existe pelo menos uma configuração compatível com qualquer perfil (qwen3.5:2b/4b + Whisper small
+ Piper em CPU), com todas as licenças compatíveis com uso pessoal. No perfil `balanced` a conversa
por voz já responde em ~1,5 s com Whisper em CPU; falta validar com microfone real e offline.
