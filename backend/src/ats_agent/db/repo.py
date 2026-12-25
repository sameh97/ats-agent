from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from ats_agent.models import NormalizedJob

INSERT_IF_NEW = """
INSERT INTO jobs (
    ats_provider, company_slug, external_id, title, description,
    url, apply_url, location, company_name, published_at, raw_payload
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (ats_provider, company_slug, external_id) DO NOTHING
RETURNING id
"""


def _params(job: NormalizedJob) -> tuple:
    return (
        job.ats_provider, job.company_slug, job.external_id, job.title,
        job.description, job.url, job.apply_url, job.location,
        job.company_name, job.published_at, Jsonb(job.raw),
    )


async def insert_job_if_new(pool: AsyncConnectionPool, job: NormalizedJob) -> int | None:
    """Return the new row's id, or None if we've already seen this job."""
    async with pool.connection() as conn:
        cur = await conn.execute(INSERT_IF_NEW, _params(job))
        row = await cur.fetchone()
    return row[0] if row else None


async def insert_new_jobs(
    pool: AsyncConnectionPool, jobs: list[NormalizedJob]
) -> list[tuple[int, NormalizedJob]]:
    """Insert a batch on ONE connection; return only the jobs that were new."""
    new: list[tuple[int, NormalizedJob]] = []
    async with pool.connection() as conn:
        for job in jobs:
            cur = await conn.execute(INSERT_IF_NEW, _params(job))
            row = await cur.fetchone()
            if row:
                new.append((row[0], job))
    return new


async def company_has_jobs(
    pool: AsyncConnectionPool, provider: str, slug: str
) -> bool:
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT 1 FROM jobs WHERE ats_provider = %s AND company_slug = %s LIMIT 1",
            (provider, slug),
        )
        return await cur.fetchone() is not None


async def get_job_for_scoring(pool: AsyncConnectionPool, job_id: int) -> dict | None:
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT title, location, description FROM jobs WHERE id = %s", (job_id,)
        )
        row = await cur.fetchone()
    if row is None:
        return None
    return {"title": row[0], "location": row[1], "description": row[2]}


async def record_prefilter(
    pool: AsyncConnectionPool, job_id: int, score: int, threshold: int
) -> None:
    status = "new" if score >= threshold else "filtered_out"
    async with pool.connection() as conn:
        await conn.execute(
            "UPDATE jobs SET fit_score = %s, status = %s WHERE id = %s",
            (score, status, job_id),
        )
