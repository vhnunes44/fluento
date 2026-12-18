# Licenças

Uso exclusivamente pessoal. Verificado em 2026-12-17.

| Componente | Licença | Observações |
|---|---|---|
| FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic, httpx | MIT / BSD | |
| React, Vite, Tailwind CSS, Vitest | MIT | |
| TypeScript, Playwright | Apache-2.0 | |
| Ollama | MIT | Aplicação instalada pelo utilizador |
| Qwen3.5 (pesos) | Apache-2.0 | Segundo ollama.com/library/qwen3.5 |
| faster-whisper | MIT | |
| Modelos Whisper (OpenAI) / conversões Systran | MIT | |
| Silero VAD | MIT | Incluído no pacote faster-whisper |
| piper-tts (piper1-gpl) | **GPL-3.0** | Usado como biblioteca num projeto pessoal não distribuído: compatível. Se o projeto alguma vez for distribuído, rever. |
| Vozes Piper | Variável por voz | Confirmar o `MODEL_CARD` de cada voz antes de usar (algumas são CC BY, outras CC0, algumas só para fins não comerciais). `download_models.py` guarda-o em `models/piper/<voz>.MODEL_CARD` |
| Voz `es_ES-davefx-medium` | CC0 (dataset) | MODEL_CARD lido em 2026-12-18; afinada a partir do modelo base rdh (CC0) |
| Voz `es_ES-sharvard-medium` | **CC BY 3.0** (dataset Sharvard, Univ. de Edimburgo, datashare.ed.ac.uk/handle/10283/574) | MODEL_CARD lido em 2026-12-18; exige atribuição; 2 locutores (M=0, F=1), ids `es_ES-sharvard-medium#M`/`#F`; afinada a partir de hifi_tts_92 |
| Voz `en_GB-alba-medium` | **CC BY 4.0** (dataset, Univ. de Edimburgo) | MODEL_CARD lido em 2026-12-18; exige atribuição; afinada a partir de hifi_tts_92 |
| PyAV / FFmpeg (incluído) | BSD / LGPL | |
| espeak-ng (fixtures de teste) | GPL-3.0 | Apenas para gerar ficheiros de teste; não é dependência da aplicação |
