import pytest

from app.application.prompts import load_prompt
from app.providers.tts.piper import split_sentences
from app.sessions.chunker import SentenceChunker


def test_chunker_emits_complete_sentences_incrementally():
    c = SentenceChunker()
    out = []
    for tok in ["¡Hola! ", "Me llamo ", "Lucía. ", "¿Y tú, ", "cómo te ", "llamas?"]:
        out += c.feed(tok)
    assert out == ["¡Hola! Me llamo Lucía."]
    assert c.flush() == "¿Y tú, cómo te llamas?"


def test_chunker_waits_for_whitespace_after_punctuation():
    c = SentenceChunker(min_chars=1)
    assert c.feed("Son las 3.") == []
    assert c.feed("5 horas. ") == ["Son las 3.5 horas."]


def test_split_sentences():
    assert split_sentences("Hola. ¿Qué tal? Bien!") == ["Hola.", "¿Qué tal?", "Bien!"]
    assert split_sentences("   ") == []


def test_conversation_prompt_renders_all_variables():
    p = load_prompt("conversation")
    text = p.render(
        teacher_name="Lucía",
        target_language="Español",
        target_variant="España",
        level="A1",
        native_language="pt-PT",
        teacher_style="paciente",
        mode="voice",
    )
    assert "Lucía" in text and "A1" in text and "{" not in text


def test_prompt_missing_variable_fails():
    with pytest.raises(KeyError):
        load_prompt("conversation").render(teacher_name="x")
