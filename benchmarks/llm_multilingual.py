"""Benchmark multilingue do LLM local (Fase 2). Mede valores REAIS no hardware atual.

Uso (no PC, com Ollama a correr):
    backend\\.venv\\Scripts\\python benchmarks\\llm_multilingual.py --models qwen3.5:4b qwen3.5:9b

Mede por modelo e idioma: carregamento, time-to-first-token, tokens/s, duração total,
e guarda as respostas para avaliação humana da qualidade (não é pontuada automaticamente).
Resultado: reports/benchmarks/llm_<timestamp>.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.providers.base import ChatMessage, GenerationOptions  # noqa: E402
from app.providers.llm.ollama import OllamaProvider  # noqa: E402

TEACHER = (
    "You are a friendly {lang} teacher. The student is level A1. Reply in {lang} only, "
    "in at most 2 short sentences, and end with one simple question."
)
CASES = {
    "es": ("Spanish (Spain)", "Hola, yo tengo de Portugal y trabajo como ingeniero."),
    "en": ("English (UK)", "Hello, I am from Portugal and I work like engineer."),
    "fr": ("French (France)", "Bonjour, je suis de Portugal et je travaille comme ingénieur."),
    "it": ("Italian", "Ciao, io sono di Portogallo e lavoro come ingegnere."),
    "de": ("German", "Hallo, ich komme aus Portugal und ich arbeite als Ingenieur."),
}


async def run_case(llm: OllamaProvider, model: str, lang: str) -> dict:
    name, user = CASES[lang]
    msgs = [ChatMessage("system", TEACHER.format(lang=name)), ChatMessage("user", user)]
    t0 = time.perf_counter()
    ttft = None
    text = []
    last = None
    async for ch in llm.stream_chat(model, msgs, GenerationOptions(max_tokens=120, temperature=0.3)):
        if ch.text and ttft is None:
            ttft = (time.perf_counter() - t0) * 1000
        text.append(ch.text)
        last = ch
    total = (time.perf_counter() - t0) * 1000
    tps = None
    if last and last.eval_count and last.eval_duration_ns:
        tps = last.eval_count / (last.eval_duration_ns / 1e9)
    return {
        "lang": lang,
        "ttft_ms": round(ttft or 0, 1),
        "total_ms": round(total, 1),
        "tokens": last.eval_count if last else None,
        "tokens_per_s": round(tps, 2) if tps else None,
        "load_ms": round(last.load_duration_ns / 1e6, 1) if last and last.load_duration_ns else None,
        "reply": "".join(text).strip(),
    }


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--langs", nargs="+", default=list(CASES))
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    ap.add_argument("--repeat", type=int, default=2, help="repetições por caso (a 1.ª inclui carregamento)")
    a = ap.parse_args()
    llm = OllamaProvider(a.url, timeout_s=600)
    h = await llm.health()
    if not h.ok:
        sys.exit(f"Ollama indisponível: {h.detail}")
    out = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "host": platform.node(),
        "platform": platform.platform(),
        "ollama": h.detail,
        "results": [],
    }
    for model in a.models:
        if model not in h.models:
            print(f"!! {model} não instalado; ignorado")
            out["results"].append({"model": model, "error": "not_installed"})
            continue
        for lang in a.langs:
            for i in range(a.repeat):
                r = await run_case(llm, model, lang)
                r |= {"model": model, "run": i + 1}
                out["results"].append(r)
                print(
                    f"{model:18s} {lang} run{i + 1}: ttft={r['ttft_ms']}ms tok/s={r['tokens_per_s']} "
                    f"total={r['total_ms']}ms | {r['reply'][:70]!r}"
                )
    dest = ROOT / "reports" / "benchmarks"
    dest.mkdir(parents=True, exist_ok=True)
    f = dest / f"llm_{datetime.now():%Y%m%d_%H%M%S}.json"
    f.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nGuardado em {f}")


if __name__ == "__main__":
    asyncio.run(main())
