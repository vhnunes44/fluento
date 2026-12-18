"""Escolha de idioma do STT entre idioma alvo e língua nativa (o aluno pode falar português)."""

from __future__ import annotations

from app.application.conversation import native_language_note
from app.application.prompts import load_prompt
from app.providers.stt.faster_whisper import choose_language

ALLOWED = ("es", "pt")


def test_clear_portuguese_is_kept_as_portuguese():
    probs = [("pt", 0.90), ("es", 0.08), ("gl", 0.02)]
    assert choose_language(probs, ALLOWED, duration_s=3.0) == "pt"


def test_spanish_is_kept_as_spanish():
    assert choose_language([("es", 0.95), ("pt", 0.04)], ALLOWED, 3.0) == "es"


def test_doubtful_portuguese_falls_back_to_target():
    # Aluno com sotaque: pt ligeiramente à frente não chega para sair do idioma alvo.
    assert choose_language([("pt", 0.55), ("es", 0.45)], ALLOWED, 3.0) == "es"


def test_short_audio_falls_back_to_target():
    assert choose_language([("pt", 0.95), ("es", 0.05)], ALLOWED, 0.6) == "es"


def test_other_language_detected_maps_into_allowed_pair():
    # Galego detetado: escolher dentro do par pelas probabilidades restantes.
    assert choose_language([("gl", 0.6), ("pt", 0.35), ("es", 0.05)], ALLOWED, 3.0) == "pt"
    assert choose_language([("gl", 0.9)], ALLOWED, 3.0) == "es"


def test_native_language_note_mentions_both_languages():
    note = native_language_note("Español")
    assert "Español" in note and "pt-PT" in note and "repeat" in note


def test_prompt_v2_asks_for_explicit_correction_and_native_handling():
    text = load_prompt("conversation", 2).render(
        teacher_name="Lucía",
        target_language="Español",
        target_variant="España",
        level="A1",
        native_language="Português europeu (pt-PT)",
        teacher_style="paciente",
        mode="voice",
    )
    assert "{" not in text
    assert "correcting the most important one" in text
    assert "do not invent a correction" in text
    assert "Português europeu (pt-PT) (or mixes languages)" in text
