"""SQLAlchemy engine, session factory and declarative Base."""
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
    # {"ca": None} still negotiates TLS and verifies against the OS trust store.
    _connect_args["ssl"] = {"ca": DB_SSL_CA}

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
