"""Carregamento de prompts versionados a partir de ``prompts/`` (requisito 17)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.config.settings import REPO_ROOT

PROMPTS_DIR = REPO_ROOT / "prompts"
_FRONT = re.compile(r"^---\n(.*?)\n---\n", re.S)


@dataclass(slots=True)
class PromptTemplate:
    id: str
    version: int
    variables: list[str]
    body: str

    def render(self, **values: str) -> str:
        missing = [v for v in self.variables if v not in values]
        if missing:
            raise KeyError(f"Variáveis em falta no prompt {self.id}: {missing}")
        out = self.body
        for k in self.variables:
            out = out.replace("{" + k + "}", str(values[k]))
        return out


def load_prompt(agent: str, version: int = 1, base: Path = PROMPTS_DIR) -> PromptTemplate:
    path = base / "agents" / agent / f"v{version}.md"
    text = path.read_text(encoding="utf-8")
    m = _FRONT.match(text)
    if not m:
        raise ValueError(f"Prompt sem front matter: {path}")
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    variables = [v.strip() for v in meta.get("variables", "[]").strip("[]").split(",") if v.strip()]
    return PromptTemplate(meta["id"], int(meta["version"]), variables, text[m.end() :].strip())
