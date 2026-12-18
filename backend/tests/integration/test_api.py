"""API + SQLite + migrações + orquestração com providers de teste (fakes)."""

import json

from sqlalchemy import inspect

from tests.conftest import read_fixture


def _events(resp) -> list[dict]:
    return [json.loads(line[6:]) for line in resp.text.splitlines() if line.startswith("data: ")]


def test_health_and_migrations(client, container):
    assert client.get("/api/health").json() == {"status": "ok"}
    tables = set(inspect(container.db.engine).get_table_names())
    assert {
        "users",
        "language_profiles",
        "teachers",
        "sessions",
        "messages",
        "session_events",
        "model_configurations",
        "application_settings",
        "alembic_version",
    } <= tables


def test_system_status_reports_providers(client):
    st = client.get("/api/system/status").json()
    assert st["llm"]["status"] == "available"
    assert st["vad"]["provider"] in ("silero", "energy")


def test_languages_endpoint(client):
    langs = client.get("/api/languages").json()
    es = next(x for x in langs if x["code"] == "es")
    es_es = next(v for v in es["variants"] if v["tag"] == "es-ES")
    assert es_es["runtime"]["tts_exact_variant"] == ["es_ES-fake-medium"]


def test_seeded_teachers(client):
    names = {t["name"] for t in client.get("/api/teachers").json()}
    assert {"Lucía", "Emma", "Camille", "Giulia", "Lukas"} <= names


def test_text_conversation_persists(client, container):
    lucia = next(t for t in client.get("/api/teachers?language=es").json() if t["name"] == "Lucía")
    s = client.post(
        "/api/sessions", json={"language_tag": "es-ES", "level": "A1", "teacher_id": lucia["id"]}
    ).json()
    r = client.post(f"/api/sessions/{s['id']}/messages", json={"text": "Hola, soy Vitor."})
    evs = _events(r)
    assert evs[-1]["type"] == "done"
    assert evs[-1]["text"] == "¡Hola! Encantada. ¿De dónde eres?"
    metrics = next(e for e in evs if e["type"] == "metrics")["metrics"]
    assert metrics["llm_ttft_ms"] is not None and metrics["time_to_first_audio_ms"] is None
    # Prompt de sistema construído com professor e nível
    system = container.llm.calls[0][0]
    assert system.role == "system" and "Lucía" in system.content and "A1" in system.content
    msgs = client.get(f"/api/sessions/{s['id']}/messages").json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]


def test_history_is_sent_on_next_turn(client, container):
    s = client.post("/api/sessions", json={"language_tag": "en-GB"}).json()
    client.post(f"/api/sessions/{s['id']}/messages", json={"text": "Hi"})
    client.post(f"/api/sessions/{s['id']}/messages", json={"text": "I'm fine"})
    roles = [m.role for m in container.llm.calls[1]]
    assert roles == ["system", "user", "assistant", "user"]


def test_unknown_language_rejected(client):
    assert client.post("/api/sessions", json={"language_tag": "xx-YY"}).status_code == 422


def test_llm_failure_is_reported(client, container):
    container.llm.fail = True
    s = client.post("/api/sessions", json={"language_tag": "es-ES"}).json()
    evs = _events(client.post(f"/api/sessions/{s['id']}/messages", json={"text": "Hola"}))
    assert evs[-1]["type"] == "error"


def test_voice_turn_pipeline_with_real_vad(client, container):
    s = client.post("/api/sessions", json={"language_tag": "es-ES", "mode": "voice_ptt"}).json()
    r = client.post(
        f"/api/sessions/{s['id']}/voice-turn",
        files={"audio": ("turn.wav", read_fixture("es_hola.wav"), "audio/wav")},
    )
    assert r.status_code == 200
    evs = _events(r)
    types = [e["type"] for e in evs]
    assert types.index("transcript") < types.index("token") < types.index("audio") < types.index("done")
    m = next(e for e in evs if e["type"] == "metrics")["metrics"]
    for k in ("vad_ms", "stt_ms", "llm_ttft_ms", "tts_first_chunk_ms", "time_to_first_audio_ms", "total_ms"):
        assert m[k] is not None, k
    # O STT recebe a fala com VAD_PAD_S de margem (o recorte é testado em test_trim_to_speech);
    # a fixture tem 1 s de silêncio de cada lado, por isso nunca recebe mais do que o original.
    trimmed = container.stt.received[0]
    assert 0 < len(trimmed) / 16000 <= m["audio_duration_ms"] / 1000
    msgs = client.get(f"/api/sessions/{s['id']}/messages").json()
    assert msgs[0]["original_transcript"] == "Hola, me llamo Vitor."


def test_voice_turn_silence(client):
    s = client.post("/api/sessions", json={"language_tag": "es-ES", "mode": "voice_ptt"}).json()
    evs = _events(
        client.post(
            f"/api/sessions/{s['id']}/voice-turn",
            files={"audio": ("s.wav", read_fixture("silence_2s.wav"), "audio/wav")},
        )
    )
    assert evs == [{"type": "no_speech", "message": "Não foi detetada fala no áudio."}]


def test_voice_turn_rejects_bad_audio(client):
    s = client.post("/api/sessions", json={"language_tag": "es-ES"}).json()
    r = client.post(f"/api/sessions/{s['id']}/voice-turn", files={"audio": ("x.bin", b"garbage" * 20)})
    assert r.status_code == 422


def test_session_end_blocks_new_messages(client):
    s = client.post("/api/sessions", json={"language_tag": "es-ES"}).json()
    assert client.post(f"/api/sessions/{s['id']}/end").json()["state"] == "COMPLETED"
    assert client.post(f"/api/sessions/{s['id']}/messages", json={"text": "x"}).status_code == 409


def test_data_persists_across_app_restart(settings, container):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings, container)) as c1:
        sid = c1.post("/api/sessions", json={"language_tag": "it-IT"}).json()["id"]
        c1.post(f"/api/sessions/{sid}/messages", json={"text": "Ciao"})
    with TestClient(create_app(settings, container)) as c2:
        assert len(c2.get(f"/api/sessions/{sid}/messages").json()) == 2
        # seed idempotente
        assert len([t for t in c2.get("/api/teachers").json() if t["name"] == "Lucía"]) == 1


def test_host_header_restricted(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


def test_voice_turn_in_native_language_is_not_forced_and_llm_is_told(client, container):
    container.stt.text, container.stt.language = "Olá, eu sou de Portugal.", "pt"
    s = client.post("/api/sessions", json={"language_tag": "es-ES", "mode": "voice_ptt"}).json()
    evs = _events(
        client.post(
            f"/api/sessions/{s['id']}/voice-turn",
            files={"audio": ("turn.wav", read_fixture("es_hola.wav"), "audio/wav")},
        )
    )
    # O STT não recebe o idioma alvo forçado: deteta entre alvo e língua nativa.
    assert container.stt.calls[-1] == {"language": None, "allowed_languages": ("es", "pt")}
    tr = next(e for e in evs if e["type"] == "transcript")
    assert tr["text"] == "Olá, eu sou de Portugal." and tr["language"] == "pt"
    sent = container.llm.calls[-1]
    assert sent[-1].role == "system" and "not in Español" in sent[-1].content
    assert sent[-2].role == "user" and sent[-2].content == "Olá, eu sou de Portugal."


def test_voice_turn_in_target_language_has_no_native_note(client, container):
    s = client.post("/api/sessions", json={"language_tag": "es-ES", "mode": "voice_ptt"}).json()
    client.post(
        f"/api/sessions/{s['id']}/voice-turn",
        files={"audio": ("turn.wav", read_fixture("es_hola.wav"), "audio/wav")},
    )
    sent = container.llm.calls[-1]
    assert sent[-1].role == "user"
    assert "correcting the most important one" in sent[0].content  # prompt v2


def test_native_detection_can_be_disabled(client, container):
    import asyncio

    from app.application.conversation import ConversationService
    from app.audio.decoding import decode_wav

    with container.db.SessionLocal() as db:
        svc = ConversationService(
            db, container.registry, container.llm, "fake:1b", container.stt, None, None, detect_native=False
        )
        s = svc.create_session("es-ES", "A1", "voice_ptt", None)

        async def run():
            return [ev async for ev in svc.voice_turn(s, decode_wav(read_fixture("es_hola.wav")), None)]

        asyncio.run(run())
    assert container.stt.calls[-1] == {"language": "es-ES", "allowed_languages": None}
