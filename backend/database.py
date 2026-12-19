"""SQLAlchemy engine, session factory and declarative Base."""
import ssl

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL, DB_SSL, DB_SSL_CA

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy .env.example to .env and fill in your "
        "TiDB Cloud connection string."
    )

_connect_args: dict = {}
if DB_SSL:
    # An SSL context verifies both the hostname and the certificate chain,
    # including when TiDB uses a publicly trusted CA and DB_SSL_CA is unset.
    _connect_args["ssl"] = ssl.create_default_context(cafile=DB_SSL_CA)

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
    pool_recycle=280,
    echo=False,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
