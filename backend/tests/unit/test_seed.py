from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.infrastructure.models import Base, Teacher
from app.infrastructure.seed import BUILTIN_TEACHERS, seed_defaults


def test_seed_updates_voice_of_existing_builtin_teachers_without_duplicates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Teacher(is_builtin=True, **{**BUILTIN_TEACHERS[0], "voice_id": "es_ES-davefx-medium"}))
        db.add(Teacher(is_builtin=False, name="Meu", language_tag="es-ES", voice_id="x", personality="", style=""))
        db.commit()
        seed_defaults(db)
        seed_defaults(db)
        rows = db.scalars(select(Teacher).where(Teacher.is_builtin.is_(True))).all()
        assert len(rows) == len(BUILTIN_TEACHERS)
        es = next(t for t in rows if t.language_tag == "es-ES")
        assert es.voice_id == "es_ES-sharvard-medium#M"
        assert db.scalars(select(Teacher).where(Teacher.name == "Meu")).one().voice_id == "x"
