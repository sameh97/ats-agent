import pytest
from pydantic import ValidationError

from ats_agent.config import Settings


def test_loads_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setenv("GREENHOUSE_SLUGS", '["stripe", "airbnb"]')

    s = Settings(_env_file=None)

    assert s.database_url == "postgresql://x"
    assert s.greenhouse_slugs == ["stripe", "airbnb"]
    assert s.fit_threshold == 75  # default


def test_missing_database_url_fails(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)