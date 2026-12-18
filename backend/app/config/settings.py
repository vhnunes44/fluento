"""Configuração central da aplicação.

Valores por defeito seguros: backend apenas em localhost, sem telemetria,
sem fornecedores cloud. Tudo pode ser alterado por variáveis de ambiente
com o prefixo ``LS_`` ou por ``backend/.env``.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LS_", env_file=".env", extra="ignore")

    app_name: str = "Language Studio"
    environment: str = "development"

    # Rede: apenas localhost por defeito (requisito 23). Acesso LAN será explícito (Fase 13).
    host: str = "127.0.0.1"
    port: int = 8765
    cors_origins: list[str] = Field(default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"])

    data_dir: Path = REPO_ROOT / "data"
    database_url: str | None = None

    # LLM (Ollama local)
    ollama_url: str = "http://127.0.0.1:11434"
    # Default validado no PC alvo (RTX 4070 SUPER 12 GB, perfil balanced). Em perfis com menos
    # VRAM use LS_LLM_MODEL=qwen3.5:4b.
    llm_model: str = "qwen3.5:9b-q4_K_M"
    llm_timeout_s: float = 180.0
    llm_keep_alive: str = "10m"

    # STT (faster-whisper)
    stt_model: str = "small"
    stt_device: str = "auto"  # auto | cpu | cuda
    stt_compute_type: str = "auto"  # auto | int8 | float16 | int8_float16
    stt_models_dir: Path = REPO_ROOT / "models" / "whisper"
    # Detetar se o aluno falou na língua nativa (pt) em vez do idioma alvo. Sem isto o Whisper
    # "traduz" o português para o idioma da sessão. Custa ~0,9 s em CPU (Whisper small int8).
    stt_detect_native: bool = True

    # TTS (Piper)
    tts_voices_dir: Path = REPO_ROOT / "models" / "piper"

    # Limites de segurança
    max_audio_upload_bytes: int = 15 * 1024 * 1024
    max_audio_seconds: float = 120.0
    max_text_chars: int = 4000

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        db_path = self.data_dir / "database" / "language_studio.db"
        return f"sqlite:///{db_path.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
