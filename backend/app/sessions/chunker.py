"""Agrupa tokens do LLM em frases completas para TTS incremental."""

from __future__ import annotations

import re

_END = re.compile(r"[.!?…](?:[\"'»”)\]]*)\s")


class SentenceChunker:
    def __init__(self, min_chars: int = 12):
        self.buf = ""
        self.min_chars = min_chars

    def feed(self, text: str) -> list[str]:
        self.buf += text
        out: list[str] = []
        while True:
            m = None
            for cand in _END.finditer(self.buf):
                if cand.end() >= self.min_chars:
                    m = cand
                    break
            if not m:
                break
            sentence, self.buf = self.buf[: m.end()].strip(), self.buf[m.end() :]
            if sentence:
                out.append(sentence)
        return out

    def flush(self) -> str | None:
        rest, self.buf = self.buf.strip(), ""
        return rest or None
