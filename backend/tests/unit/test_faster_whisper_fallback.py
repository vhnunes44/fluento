"""device=auto: se CUDA for escolhido mas as DLLs cuBLAS/cuDNN faltarem, cair para CPU int8."""

from __future__ import annotations

import sys
import types

import pytest

from app.providers.stt.faster_whisper import FasterWhisperProvider


class _Inner:
    def __init__(self, device: str):
        self.device = device


def _install_fake(monkeypatch, cuda_works: bool) -> list[tuple[str, str]]:
    calls: list[tuple[str, str]] = []

    class FakeWhisperModel:
        def __init__(self, path, device, compute_type, local_files_only):
            calls.append((device, compute_type))
            self.model = _Inner("cuda" if device == "auto" else device)

        def transcribe(self, audio, **kw):
            if self.model.device == "cuda" and not cuda_works:
                raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
            return iter([]), None

    mod = types.ModuleType("faster_whisper")
    mod.WhisperModel = FakeWhisperModel
    monkeypatch.setitem(sys.modules, "faster_whisper", mod)
    return calls


@pytest.mark.parametrize(
    ("cuda_works", "expected_device", "expected_calls"),
    [
        (False, "cpu", [("auto", "default"), ("cpu", "int8")]),
        (True, "cuda", [("auto", "default")]),
    ],
)
def test_auto_device_falls_back_to_cpu_when_cuda_libs_missing(
    monkeypatch, tmp_path, cuda_works, expected_device, expected_calls
):
    calls = _install_fake(monkeypatch, cuda_works)
    p = FasterWhisperProvider("small", tmp_path, device="auto")
    p._load()
    assert p.active_device == expected_device
    assert calls == expected_calls


def test_explicit_device_is_not_overridden(monkeypatch, tmp_path):
    calls = _install_fake(monkeypatch, cuda_works=False)
    p = FasterWhisperProvider("small", tmp_path, device="cpu", compute_type="int8")
    p._load()
    assert calls == [("cpu", "int8")] and p.active_device == "cpu"
