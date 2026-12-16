"""
SQLAlchemy database initialization.
"""
import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def database_url() -> str:
    """Normalize DATABASE_URL for SQLAlchemy.

    Railway can hand out postgres://, which SQLAlchemy rejects. The driver is
    named explicitly because newer SQLAlchemy changed the default PostgreSQL
    driver from psycopg2 to psycopg 3; without +psycopg2 the driver in use
    depends on whichever SQLAlchemy version pip happens to install.
    """
    url = os.getenv("DATABASE_URL", "")
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url
