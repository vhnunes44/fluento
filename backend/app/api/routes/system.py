from __future__ import annotations

import asyncio
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_container
from app.application.container import Container

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/system/status")
async def status(c: Container = Depends(get_container)) -> dict:
    llm, stt, tts, vad = await asyncio.gather(c.llm.health(), c.stt.health(), c.tts.health(), c.vad.health())

    def fmt(name: str, h) -> dict:
        return {"provider": name, "status": h.status.value, "detail": h.detail, "models": h.models}

    return {
        "llm": fmt(c.llm.name, llm)
        | {"selected_model": c.settings.llm_model, "selected_installed": c.settings.llm_model in llm.models},
        "stt": fmt(c.stt.name, stt) | {"selected_model": c.settings.stt_model},
        "tts": fmt(c.tts.name, tts),
        "vad": fmt(c.vad.name, vad),
    }


@router.get("/languages")
async def languages(c: Container = Depends(get_container)) -> list[dict]:
    stt_h, tts_h = await asyncio.gather(c.stt.health(), c.tts.health())
    voices = c.tts.list_voices()
    out = []
    for info in c.registry.all():
        out.append(
            {
                "code": info.code,
                "name_pt": info.name_pt,
                "endonym": info.endonym,
                "priority": info.priority,
                "direction": info.direction,
                "script": info.script,
                "variants": [
                    {
                        **v,
                        "runtime": c.registry.runtime_capabilities(
                            v["tag"], c.stt.capabilities(), voices, stt_h.ok, tts_h.ok
                        ),
                    }
                    for v in info.variants
                ],
            }
        )
    return out


@router.get("/models/llm")
async def llm_models(c: Container = Depends(get_container)) -> dict:
    h = await c.llm.health()
    if h.status.value == "unreachable":
        raise HTTPException(503, h.detail)
    models = await c.llm.list_models() if hasattr(c.llm, "list_models") else []
    return {"selected": c.settings.llm_model, "installed": models}


@router.get("/voices")
async def voices(c: Container = Depends(get_container)) -> list[dict]:
    return [asdict(v) for v in c.tts.list_voices()]
