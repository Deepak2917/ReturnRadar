"""SQLAlchemy database setup and session management."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base ORM class for all ReturnRadar models."""


def create_db_engine(database_url: str | None = None):
    """Create a configured SQLAlchemy engine for SQLite or compatible URLs."""
    settings = get_settings()
    url = database_url or settings.database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args, future=True)

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def init_db(target_engine=None) -> None:
    """Create all tables if they do not exist and apply safe SQLite column additions."""
    import app.models  # noqa: F401 - ensures all ORM models are registered
    from sqlalchemy import text

    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)

    if eng.url.drivername.startswith("sqlite"):
        with eng.begin() as conn:
            for tbl in ("policy_documents", "policy_clauses"):
                cols = {row[1] for row in conn.execute(text(f"PRAGMA table_info({tbl})")).fetchall()}
                if cols and "language" not in cols:
                    conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN language VARCHAR(16) NOT NULL DEFAULT 'en'"))


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
