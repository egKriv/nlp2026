import os
from psycopg_pool import ConnectionPool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/poetry"
)

pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=True)


def db_conn():
    with pool.connection() as conn:
        yield conn
