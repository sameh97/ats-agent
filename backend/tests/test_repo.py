import pytest
import pytest_asyncio

from ats_agent.db.migrate import run_migrations
from ats_agent.db.pool import make_pool
from ats_agent.db.repo import insert_job_if_new
from ats_agent.models import NormalizedJob

TEST_DB = "postgresql://postgres:postgres@localhost:5432/ats_agent_test"


@pytest_asyncio.fixture
async def pool():
    run_migrations(TEST_DB)
    pool = make_pool(TEST_DB)
    await pool.open()
    async with pool.connection() as conn:
        await conn.execute("TRUNCATE jobs RESTART IDENTITY")
    yield pool
    await pool.close()


def make_job(**overrides) -> NormalizedJob:
    data = dict(
        ats_provider="greenhouse", company_slug="stripe", external_id="1",
        title="Engineer", url="https://x/1", apply_url="https://x/1", raw={"a": 1},
    )
    return NormalizedJob(**{**data, **overrides})


async def test_first_insert_returns_id(pool):
    assert await insert_job_if_new(pool, make_job()) is not None


async def test_duplicate_insert_returns_none(pool):
    await insert_job_if_new(pool, make_job())
    assert await insert_job_if_new(pool, make_job()) is None


async def test_same_external_id_different_company_is_new(pool):
    await insert_job_if_new(pool, make_job())
    assert await insert_job_if_new(pool, make_job(company_slug="airbnb")) is not None