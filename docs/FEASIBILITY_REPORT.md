# Relatório de viabilidade

**Estado: PARTIALLY_VALIDATED.** A análise abaixo é teórica e baseada em documentação oficial.
Nenhuma latência foi medida no hardware do utilizador. Os campos "medido" serão preenchidos com
`.\language-studio.ps1 benchmark` (resultados em `reports/benchmarks/`).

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
| Latência medida | por medir | por medir | por medir | por medir |

Tamanhos: Qwen3.5 9b Q4_K_M 6.6–7.6 GB segundo ollama.com (a página mostra os dois valores);
tamanhos de 2b/4b por confirmar no `ollama pull`; Whisper small ≈ 0.5 GB; voz Piper medium ≈ 60 MB.
Os requisitos de RAM/VRAM acima são estimativas a partir destes tamanhos, não medições.

## Critérios de qualidade para escolher o LLM

O benchmark `benchmarks/llm_multilingual.py` mede TTFT, tokens/s e duração em en/es/fr/it/de e
guarda as respostas a uma frase com erro típico ("yo tengo de Portugal"). A qualidade pedagógica
(idioma correto, comprimento, correção por reformulação, pergunta final) é avaliada por leitura
humana nesta fase; a avaliação automática estruturada entra com o Correction Engine (Fase 6).

## Conclusão provisória

Existe pelo menos uma configuração compatível com qualquer perfil (qwen3.5:2b/4b + Whisper small
+ Piper em CPU), com todas as licenças compatíveis com uso pessoal. A viabilidade de uma conversa
por voz fluida depende de medições no PC e fica por confirmar.
