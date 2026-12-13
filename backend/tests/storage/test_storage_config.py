from __future__ import annotations

import pytest

from Storage import postgres_url


@pytest.mark.parametrize(
    ("connection_string", "driver"),
    [
        ("postgres://user:password@localhost:5432/evolve", "postgresql+psycopg"),
        ("postgresql://user:password@localhost:5432/evolve", "postgresql+psycopg"),
        ("postgresql+psycopg://user:password@localhost:5432/evolve", "postgresql+psycopg"),
    ],
)
def test_postgres_url_uses_psycopg_for_database_url(connection_string, driver):
    assert postgres_url({"DATABASE_URL": connection_string}).drivername == driver
