
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def create_database(database_url):
    if not database_url:
        raise ValueError("DATABASE_URL is required.")

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )

    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    engine_options = {}

    if database_url.startswith("sqlite"):
        engine_options["connect_args"] = {
            "check_same_thread": False
        }

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        **engine_options
    )

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )

    return engine, session_factory
    
