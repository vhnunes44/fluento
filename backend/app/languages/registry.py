"""Language capability registry (requisito 6.2).

Os dados estáticos vêm de ``language_packs/*.json``. As capacidades de voz são
calculadas em tempo de execução a partir dos providers instalados, para nunca
anunciar suporte que não existe na máquina.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from app.config.settings import REPO_ROOT
from app.providers.base import Capabilities, Voice

PACKS_DIR = REPO_ROOT / "language_packs"
VALIDATION_STATES = {
    "NOT_STARTED",
    "IN_PROGRESS",
    "BLOCKED",
    "IMPLEMENTED_UNVERIFIED",
    "PARTIALLY_VALIDATED",
    "VALIDATED",
    "FAILED",
    "DEFERRED",
}


@dataclass(slots=True)
class LanguageInfo:
    code: str
    name_pt: str
    endonym: str
    script: str
    direction: str
    priority: bool
    variants: list[dict]
    suggested_tts_voices: list[str]
    transliteration: bool
    pronunciation_assessment: str
    curriculum: str
    validation: dict[str, str]
    known_limitations: list[str] = field(default_factory=list)

    def variant_tags(self) -> list[str]:
        return [v["tag"] for v in self.variants]


class LanguageRegistry:
    def __init__(self, packs_dir: Path = PACKS_DIR):
        self._langs: dict[str, LanguageInfo] = {}
        for f in sorted(Path(packs_dir).glob("*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            for k, v in data["validation"].items():
                if v not in VALIDATION_STATES:
                    raise ValueError(f"{f.name}: estado de validação inválido {k}={v}")
            self._langs[data["code"]] = LanguageInfo(**data)

    def all(self) -> list[LanguageInfo]:
        return list(self._langs.values())

    def get(self, code_or_tag: str) -> LanguageInfo | None:
        return self._langs.get(code_or_tag.split("-")[0].lower())

    def is_known_tag(self, tag: str) -> bool:
        info = self.get(tag)
        return bool(info and (tag in info.variant_tags() or tag == info.code))

    def runtime_capabilities(
        self, tag: str, stt: Capabilities | None, voices: list[Voice], stt_ok: bool, tts_ok: bool
    ) -> dict:
        info = self.get(tag)
        if info is None:
            raise KeyError(tag)
        tag_norm = tag.replace("_", "-")
        matching = [v for v in voices if v.language_tag == tag_norm]
        same_lang = [v for v in voices if v.language_tag.split("-")[0] == info.code]
        return {
            "tag": tag,
            "text": "depends_on_llm_benchmark",
            "stt": bool(stt_ok and stt and stt.supports_language(info.code)),
            "tts_exact_variant": [v.id for v in matching] if tts_ok else [],
            "tts_same_language": [v.id for v in same_lang] if tts_ok else [],
            "pronunciation_assessment": info.pronunciation_assessment,
            "curriculum": info.curriculum,
            "validation": info.validation,
            "known_limitations": info.known_limitations,
        }
