from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.infrastructure.models import Base, Teacher
from app.infrastructure.seed import BUILTIN_TEACHERS, seed_defaults


def test_seed_updates_existing_builtin_teacher_in_place_without_duplicates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        # Base de dados antiga: professora es-ES "Lucía" com a voz davefx.
        old = Teacher(
            is_builtin=True,
            name="Lucía",
            language_tag="es-ES",
            voice_id="es_ES-davefx-medium",
            personality="Calorosa e paciente, de Madrid.",
            style="paciente, encorajadora",
        )
        db.add(old)
        db.add(Teacher(is_builtin=False, name="Meu", language_tag="es-ES", voice_id="x", personality="", style=""))
        db.commit()
        old_id = old.id
        seed_defaults(db)
        seed_defaults(db)
        rows = db.scalars(select(Teacher).where(Teacher.is_builtin.is_(True))).all()
        assert len(rows) == len(BUILTIN_TEACHERS)
        es = next(t for t in rows if t.language_tag == "es-ES")
        assert es.id == old_id  # renomeado no mesmo registo (sessões antigas continuam ligadas)
        assert (es.name, es.voice_id) == ("Mateo", "es_ES-sharvard-medium#M")
        assert es.personality == "Caloroso e paciente, de Madrid."
        assert db.scalars(select(Teacher).where(Teacher.name == "Meu")).one().voice_id == "x"
