"""Benchmark do pipeline de voz com modelos REAIS (Fase 3).

Usa as fixtures de áudio em backend/tests/fixtures/audio e mede: VAD, STT, TTFT do LLM,
primeira síntese TTS e tempo até ao primeiro áudio, através do mesmo ConversationService
usado pela aplicação. Requer Ollama + modelo, Whisper e vozes Piper instalados.

    backend\\.venv\\Scripts\\python benchmarks\\voice_pipeline.py --lang es-ES --repeat 3

Resultado: reports/benchmarks/voice_<timestamp>.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.application.container import build_container  # noqa: E402
from app.application.conversation import ConversationService  # noqa: E402
from app.audio.decoding import decode_wav  # noqa: E402
from app.config.settings import Settings  # noqa: E402
from app.infrastructure.migrate import upgrade_to_head  # noqa: E402

FIXTURES = {"es": "es_hola.wav", "en": "en_hello.wav"}


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="es-ES")
    ap.add_argument("--repeat", type=int, default=3)
    a = ap.parse_args()
    tmp = ROOT / "data" / "benchmarks"
    settings = Settings(data_dir=tmp)
    c = build_container(settings)
    for name, h in (("llm", await c.llm.health()), ("stt", await c.stt.health()), ("tts", await c.tts.health())):
        if not h.ok:
            sys.exit(f"{name} indisponível: {h.detail}")
    upgrade_to_head(c.db.url)
    fixture = FIXTURES[a.lang[:2]]
    audio = decode_wav((ROOT / "backend" / "tests" / "fixtures" / "audio" / fixture).read_bytes())
    voices = [v for v in c.tts.list_voices() if v.language_tag[:2] == a.lang[:2]]
    if not voices:
        sys.exit(f"Sem voz Piper para {a.lang}")
    runs = []
    with c.db.SessionLocal() as db:
        svc = ConversationService(db, c.registry, c.llm, settings.llm_model, c.stt, c.tts, c.vad)
        s = svc.create_session(a.lang, "A1", "voice_ptt", None)
        for i in range(a.repeat):
            m, transcript, reply = None, None, None
            async for ev in svc.voice_turn(s, audio, voices[0].id):
                if ev["type"] == "metrics":
                    m = ev["metrics"]
                elif ev["type"] == "transcript":
                    transcript = ev["text"]
                elif ev["type"] == "done":
                    reply = ev["text"]
                elif ev["type"] == "error":
                    sys.exit(f"Erro: {ev['message']}")
            runs.append({"run": i + 1, "transcript": transcript, "reply": reply, "metrics": m})
            print(
                f"run{i + 1}: stt={m['stt_ms']}ms ttft={m['llm_ttft_ms']}ms tts1={m['tts_first_chunk_ms']}ms "
                f"first_audio={m['time_to_first_audio_ms']}ms total={m['total_ms']}ms"
            )
    out = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "lang": a.lang,
        "llm": settings.llm_model,
        "stt": settings.stt_model,
        "voice": voices[0].id,
        "fixture": fixture,
        "runs": runs,
    }
    dest = ROOT / "reports" / "benchmarks"
    dest.mkdir(parents=True, exist_ok=True)
    f = dest / f"voice_{datetime.now():%Y%m%d_%H%M%S}.json"
    f.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Guardado em {f}")


if __name__ == "__main__":
    asyncio.run(main())
