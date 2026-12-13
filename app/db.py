import os
from contextlib import contextmanager
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import sessionmaker
from .models import Base

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get('RUNTIME_DIR', ROOT / 'runtime')).resolve()
RUNTIME.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql+psycopg://p4_app@127.0.0.1:55439/insurance_final')
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=5)
Session = sessionmaker(engine, expire_on_commit=False)
Legacy = automap_base(metadata=Base.metadata)
_ready = False


def prepare():
    global _ready
    if not _ready:
        # No generated relationships: services batch-load explicitly and avoid N+1.
        Base.metadata.reflect(engine, schema='insurance')
        Legacy.prepare(generate_relationship=lambda *a, **k: None)
        _ready = True


@contextmanager
def transaction():
    with Session.begin() as session:
        yield session
