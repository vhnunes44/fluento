"""device=auto: sem as DLLs cuBLAS 12/cuDNN 9 o Whisper deve ir para CPU int8 (não CUDA)."""

from __future__ import annotations

import sys
import types

import pytest

from app.providers.stt import faster_whisper as fw
from app.providers.stt.faster_whisper import FasterWhisperProvider


class _Inner:
    def __init__(self, device: str):
        self.device = device


def _install_fake(monkeypatch) -> list[tuple[str, str]]:
    calls: list[tuple[str, str]] = []

    class FakeWhisperModel:
        def __init__(self, path, device, compute_type, local_files_only):
            calls.append((device, compute_type))
            self.model = _Inner("cuda" if device == "auto" else device)

    mod = types.ModuleType("faster_whisper")
    mod.WhisperModel = FakeWhisperModel
    monkeypatch.setitem(sys.modules, "faster_whisper", mod)
    return calls


@pytest.mark.parametrize(
    ("cuda_libs", "expected_device", "expected_calls"),
    [
        (False, "cpu", [("cpu", "int8")]),
        (True, "cuda", [("auto", "default")]),
    ],
)
def test_auto_device_uses_cpu_when_cuda_libs_missing(
    monkeypatch, tmp_path, cuda_libs, expected_device, expected_calls
):
    calls = _install_fake(monkeypatch)
    monkeypatch.setattr(fw, "cuda_runtime_available", lambda: cuda_libs)
    p = FasterWhisperProvider("small", tmp_path, device="auto")
    p._load()
    assert p.active_device == expected_device
    assert calls == expected_calls


def test_explicit_device_is_not_overridden(monkeypatch, tmp_path):
    calls = _install_fake(monkeypatch)
    monkeypatch.setattr(fw, "cuda_runtime_available", lambda: False)
    p = FasterWhisperProvider("small", tmp_path, device="cuda", compute_type="float16")
    p._load()
    assert calls == [("cuda", "float16")] and p.active_device == "cuda"


def test_cuda_runtime_probe_returns_bool():
    assert isinstance(fw.cuda_runtime_available(), bool)
