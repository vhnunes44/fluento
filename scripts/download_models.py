"""Download EXPLÍCITO de modelos locais (requisito 3: nunca descarregar sem mostrar requisitos).

Uso:
    python scripts/download_models.py --list
    python scripts/download_models.py whisper:small piper:es_ES-davefx-medium --yes
    python scripts/download_models.py ollama:qwen3.5:4b --yes

Sem ``--yes`` apenas mostra o que seria descarregado, de onde, tamanho e licença.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

# Tamanhos aproximados (fontes oficiais em 2026-12-17); o valor real é mostrado no download.
CATALOG: dict[str, dict] = {
    "ollama:qwen3.5:2b": {
        "size": "por confirmar (ollama pull)",
        "source": "ollama.com/library/qwen3.5",
        "license": "Apache-2.0",
    },
    "ollama:qwen3.5:4b": {
        "size": "por confirmar (ollama pull)",
        "source": "ollama.com/library/qwen3.5",
        "license": "Apache-2.0",
    },
    "ollama:qwen3.5:9b": {
        "size": "6.6-7.6 GB (Q4_K_M + visão)",
        "source": "ollama.com/library/qwen3.5",
        "license": "Apache-2.0",
    },
    "whisper:small": {
        "size": "~0.5 GB",
        "source": "huggingface.co/Systran/faster-whisper-small",
        "license": "MIT",
    },
    "whisper:medium": {
        "size": "~1.5 GB",
        "source": "huggingface.co/Systran/faster-whisper-medium",
        "license": "MIT",
    },
    "whisper:large-v3-turbo": {
        "size": "~1.6 GB",
        "source": "huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo",
        "license": "MIT",
    },
}
PIPER_VOICES = {
    "es_ES-davefx-medium",
    "es_ES-sharvard-medium",
    "en_GB-alba-medium",
    "en_GB-cori-medium",
    "en_US-lessac-medium",
    "fr_FR-siwis-medium",
    "it_IT-paola-medium",
    "de_DE-thorsten-medium",
    "pt_PT-tugão-medium",
}
for v in PIPER_VOICES:
    CATALOG[f"piper:{v}"] = {
        "size": "~60 MB",
        "source": "huggingface.co/rhasspy/piper-voices",
        "license": "ver MODEL_CARD da voz (varia: CC BY, CC0, etc.)",
    }


def describe(key: str) -> str:
    m = CATALOG[key]
    return f"{key:40s} {m['size']:28s} {m['license']:30s} {m['source']}"


def piper_card_path(voice: str) -> str:
    """Caminho do MODEL_CARD no repositório rhasspy/piper-voices (ex.: es/es_ES/davefx/medium/MODEL_CARD)."""
    locale, speaker, quality = voice.split("-", 2)
    return f"{locale.split('_')[0]}/{locale}/{speaker}/{quality}/MODEL_CARD"


def fetch_piper_model_card(voice: str, out: Path) -> Path:
    """Guarda o MODEL_CARD ao lado da voz (licença e origem dos dados) e mostra-o."""
    from huggingface_hub import hf_hub_download

    src = hf_hub_download("rhasspy/piper-voices", piper_card_path(voice))
    dst = out / f"{voice}.MODEL_CARD"
    shutil.copyfile(src, dst)
    print(f"MODEL_CARD {voice} -> {dst}")
    print(dst.read_text(encoding="utf-8", errors="replace").strip())
    return dst


def download(key: str) -> None:
    kind, name = key.split(":", 1)
    if kind == "ollama":
        if not shutil.which("ollama"):
            sys.exit("Ollama não está instalado. Ver docs/DEVELOPMENT_GUIDE.md.")
        subprocess.run(["ollama", "pull", name], check=True)
    elif kind == "whisper":
        from faster_whisper.utils import download_model

        out = MODELS / "whisper" / f"faster-whisper-{name}"
        download_model(name, output_dir=str(out))
        print(f"Whisper {name} -> {out}")
    elif kind == "piper":
        out = MODELS / "piper"
        out.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, "-m", "piper_tts.download_voices", "--data-dir", str(out), name], check=True
        )
        fetch_piper_model_card(name, out)
    else:
        sys.exit(f"Tipo desconhecido: {kind}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--yes", action="store_true", help="confirmar o download")
    a = ap.parse_args()
    if a.list or not a.models:
        print(f"{'modelo':40s} {'tamanho':28s} {'licença':30s} origem")
        for k in sorted(CATALOG):
            print(describe(k))
        return
    unknown = [m for m in a.models if m not in CATALOG]
    if unknown:
        sys.exit(f"Desconhecido(s): {unknown}. Use --list.")
    print("Vai ser descarregado:")
    for m in a.models:
        print("  " + describe(m))
    if not a.yes:
        print("\nNada foi descarregado. Repita com --yes para confirmar.")
        return
    for m in a.models:
        download(m)


if __name__ == "__main__":
    main()
