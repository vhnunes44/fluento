"""Dados iniciais reais (não fictícios): utilizador local e professores base."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import Teacher, User

BUILTIN_TEACHERS = [
    dict(
        name="Mateo",  # era "Lucía"; renomeado pelo utilizador ao escolher voz masculina (2026-12-18)
        language_tag="es-ES",
        # Escolhida pelo utilizador após comparar amostras (2026-12-18); fallback automático se não instalada.
        voice_id="es_ES-sharvard-medium#M",
        personality="Caloroso e paciente, de Madrid.",
        style="paciente, encorajador, frases curtas, corrige por reformulação",
    ),
    dict(
        name="Emma",
        language_tag="en-GB",
        voice_id="en_GB-alba-medium",
        personality="Descontraída, gosta de viagens.",
        style="conversacional, perguntas abertas",
    ),
    dict(
        name="Camille",
        language_tag="fr-FR",
        voice_id="fr_FR-siwis-medium",
        personality="Simpática e curiosa.",
        style="paciente, frases curtas",
    ),
    dict(
        name="Giulia",
        language_tag="it-IT",
        voice_id="it_IT-paola-medium",
        personality="Expressiva e alegre.",
        style="paciente, frases curtas",
    ),
    dict(
        name="Lukas",
        language_tag="de-DE",
        voice_id="de_DE-thorsten-medium",
        personality="Calmo e metódico.",
        style="claro, estruturado, frases curtas",
    ),
]


def seed_defaults(db: Session) -> None:
    if db.scalars(select(User)).first() is None:
        db.add(User(display_name="Aluno"))
    # Um professor de origem por idioma: identificado pelo language_tag, para que renomear (ex.: Lucía ->
    # Mateo) ou mudar a voz atualize o registo existente (e as sessões que o referem) em vez de duplicar.
    existing = {t.language_tag: t for t in db.scalars(select(Teacher).where(Teacher.is_builtin.is_(True)))}
    for t in BUILTIN_TEACHERS:
        row = existing.get(t["language_tag"])
        if row is None:
            db.add(Teacher(is_builtin=True, **t))
            continue
        for field, value in t.items():
            if getattr(row, field) != value:
                setattr(row, field, value)
    db.commit()
