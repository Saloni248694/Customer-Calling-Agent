"""PostgreSQL engine, sessions, and connection check."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.config import get_database_url
from app.db.models import Base

_engine: Engine | None = None
_session_factory: sessionmaker | None = None


class DatabaseConnectionError(ConnectionError):
    """Raised when PostgreSQL cannot be reached. The message never includes the URL."""


def build_engine(url: str | None = None) -> Engine:
    return create_engine(
        url or get_database_url(),
        pool_pre_ping=True,
        connect_args={"timeout": 5},
    )


def get_engine() -> Engine:
    global _engine, _session_factory
    if _engine is None:
        _engine = build_engine()
        _session_factory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def get_sessionmaker() -> sessionmaker:
    get_engine()
    if _session_factory is None:
        raise DatabaseConnectionError("PostgreSQL session factory is not ready.")
    return _session_factory


def check_postgres_connection(engine: Engine | None = None) -> None:
    target = engine or get_engine()
    try:
        with target.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            "PostgreSQL connection failed. Check DATABASE_URL and that PostgreSQL is running."
        ) from exc


def create_tables(engine: Engine | None = None) -> None:
    Base.metadata.create_all(engine or get_engine())
