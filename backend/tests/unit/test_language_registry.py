from app.languages.registry import LanguageRegistry
from app.providers.base import Capabilities, Voice


def test_priority_languages_present():
    reg = LanguageRegistry()
    priority = {lang.code for lang in reg.all() if lang.priority}
    assert priority == {"en", "es", "fr", "it", "de"}


def test_variants_are_distinct():
    reg = LanguageRegistry()
    assert {"es-ES", "es-MX"} <= set(reg.get("es").variant_tags())
    assert {"pt-PT", "pt-BR"} <= set(reg.get("pt").variant_tags())
    assert reg.is_known_tag("en-GB")
    assert not reg.is_known_tag("xx-YY")


def test_nothing_is_claimed_validated_yet():
    for lang in LanguageRegistry().all():
        assert all(v != "VALIDATED" for v in lang.validation.values())


def test_runtime_caps_do_not_invent_voice_support():
    reg = LanguageRegistry()
    caps = reg.runtime_capabilities("de-DE", Capabilities(languages=frozenset({"de"})), [], True, True)
    assert caps["stt"] is True
    assert caps["tts_exact_variant"] == [] and caps["tts_same_language"] == []
    caps2 = reg.runtime_capabilities("es-MX", None, [Voice("es_ES-x-medium", "es-ES", "x")], False, True)
    assert caps2["stt"] is False
    assert caps2["tts_exact_variant"] == [] and caps2["tts_same_language"] == ["es_ES-x-medium"]
