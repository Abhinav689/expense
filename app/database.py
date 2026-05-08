from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from urllib.parse import quote_plus, urlparse
from dotenv import load_dotenv

load_dotenv()

def _resolve_database_url() -> str:
    """
    Resolve and validate the database URL from environment.
    Preference order keeps compatibility with hosted environments.
    """
    database_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("RENDER_DATABASE_URL")
        or os.getenv("AIVEN_DATABASE_URL")
    )

    # Fallback: build URL from discrete PostgreSQL env vars often provided by hosts.
    if not database_url:
        pg_host = os.getenv("PGHOST") or os.getenv("POSTGRES_HOST")
        pg_port = os.getenv("PGPORT") or os.getenv("POSTGRES_PORT") or "5432"
        pg_db = os.getenv("PGDATABASE") or os.getenv("POSTGRES_DB")
        pg_user = os.getenv("PGUSER") or os.getenv("POSTGRES_USER")
        pg_password = os.getenv("PGPASSWORD") or os.getenv("POSTGRES_PASSWORD")
        pg_sslmode = os.getenv("PGSSLMODE") or os.getenv("POSTGRES_SSLMODE")
        running_on_render = os.getenv("RENDER") == "true"

        if pg_host and pg_db and pg_user and pg_password:
            encoded_password = quote_plus(pg_password)
            database_url = (
                f"postgresql://{pg_user}:{encoded_password}@{pg_host}:{pg_port}/{pg_db}"
            )
            if pg_sslmode:
                database_url = f"{database_url}?sslmode={pg_sslmode}"
            elif running_on_render:
                # Render-managed databases require TLS.
                database_url = f"{database_url}?sslmode=require"

    if not database_url:
        raise RuntimeError(
            "Database URL is not set. Configure DATABASE_URL "
            "(e.g. postgresql://user:pass@host:port/db?sslmode=require), "
            "or provide PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD."
        )

    # Some platforms expose postgres:// which should be normalized for SQLAlchemy.
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    parsed = urlparse(database_url)
    host = (parsed.hostname or "").strip().lower()
    running_on_render = os.getenv("RENDER") == "true"
    if running_on_render and host in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError(
            "Invalid DATABASE_URL for Render: host points to localhost. "
            "Set it to your managed Postgres host (or attach a Render Postgres database)."
        )
    return database_url

DATABASE_URL = _resolve_database_url()
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Configure a PostgreSQL URL "
        "(e.g. postgresql://user:pass@host:port/db?sslmode=require)."
    )

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()