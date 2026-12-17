# Estratégia de testes

| Camada | Ferramenta | Onde | Corre por defeito |
|---|---|---|---|
| Unitários backend | pytest | `backend/tests/unit` | Sim |
| Integração (API + SQLite + migrações + orquestração) | pytest + TestClient | `backend/tests/integration/test_api.py` | Sim |
| Modelos reais (quality gates) | pytest `-m real_models` | `backend/tests/integration/test_real_models.py` | Não: `.\language-studio.ps1 test -RealModels` |
| Frontend | Vitest | `frontend/tests` | Sim |
| Benchmarks | scripts Python | `benchmarks/` | Manual |

## Regras

- Os providers de teste (`tests/fakes.py`) servem para testar orquestração e persistência. **Não provam** que os modelos funcionam.
- O VAD Silero é testado a sério (modelo real incluído no pacote) com fixtures de fala sintética.
- Testes `real_models` nunca são marcados como aprovados sem terem corrido no PC.
- Fixtures de áudio: `backend/tests/fixtures/audio` (espeak-ng, 16 kHz mono, 1 s de silêncio antes e depois).
