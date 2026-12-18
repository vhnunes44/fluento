from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application.container import Container
from app.config.settings import Settings
from app.infrastructure.db import Database
from app.languages.registry import LanguageRegistry
from app.main import create_app
from app.providers.vad.silero import SileroVAD
from tests.fakes import FakeLLM, FakeSTT, FakeTTS

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path, llm_model="fake:1b")


@pytest.fixture
def container(settings) -> Container:
    return Container(
        settings=settings,
        db=Database(settings.resolved_database_url),
        registry=LanguageRegistry(),
        llm=FakeLLM(),
        stt=FakeSTT(),
        tts=FakeTTS(),
        vad=SileroVAD(),
    )


@pytest.fixture
def client(settings, container):
    app = create_app(settings, container)
    with TestClient(app) as c:
        yield c


def read_fixture(name: str) -> bytes:
    return (FIXTURES / "audio" / name).read_bytes()
