import os
from pathlib import Path

# ВАЖНО: перетираем DATABASE_URL ДО импорта app,
# чтобы ConnectionPool создался на тестовой БД.
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/poetry_test",
)

import pytest
from fastapi.testclient import TestClient
from psycopg import connect

from app.main import app

TESTS_DIR = Path(__file__).parent


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    """Пересоздаём схему и заливаем seed один раз на сессию."""
    dsn = os.environ["DATABASE_URL"]
    with connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "DROP TABLE IF EXISTS "
            "rhyme_contexts, rhyme_matches, rhyme_match_types, "
            "dictionary_words, lemmas, poems, authors CASCADE"
        )
        cur.execute((TESTS_DIR / "schema.sql").read_text())
        cur.execute((TESTS_DIR / "seed.sql").read_text())
    yield


@pytest.fixture(scope="session")
def client(setup_db):
    with TestClient(app) as c:
        yield c
