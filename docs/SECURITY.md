# Segurança

## Medidas implementadas (Marco 1)

- Backend só em `127.0.0.1`; `TrustedHostMiddleware` (localhost); CORS restrito a `http://127.0.0.1:5173`/`localhost:5173`; métodos GET/POST.
- Validação de inputs com Pydantic (tamanho de texto ≤ 4000, níveis CEFR, idiomas conhecidos).
- Áudio: limite de 15 MB e 120 s; descodificação defensiva; formatos não suportados rejeitados com 422.
- Identificadores de voz validados (sem `/`, `..`): proteção contra path traversal.
- Modelos não têm acesso a ferramentas, comandos ou ficheiros; a saída do LLM é apenas texto mostrado/sintetizado.
- Sem downloads implícitos; sem executáveis descarregados pelo código. `download_models.py` exige `--yes`.
- `stop` só termina PIDs registados pelo próprio script e confirma o nome do processo.
- Logs não incluem mensagens nem transcrições.

## Por fazer

- Autenticação e HTTPS local para acesso LAN (Fase 13).
- Verificação de hashes de modelos descarregados.
- Auditoria de dependências (`pip-audit`, `npm audit`) no `doctor` (Fase 15).
