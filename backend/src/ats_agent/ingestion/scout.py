import asyncio
import logging

import httpx
from psycopg_pool import AsyncConnectionPool

from ats_agent.config import Settings
from ats_agent.db.repo import company_has_jobs, insert_new_jobs
from ats_agent.ingestion import greenhouse
from ats_agent.ingestion.base import JobFetcher
from ats_agent.models import NormalizedJob

logger = logging.getLogger(__name__)

# Add lever / ashby here as you build them
FETCHERS: dict[str, JobFetcher] = {
    "greenhouse": greenhouse.fetch_jobs,
}

NewJobs = list[tuple[int, NormalizedJob]]


async def scout_company(
    pool: AsyncConnectionPool, client: httpx.AsyncClient, provider: str, slug: str
) -> NewJobs:
    jobs = await FETCHERS[provider](client, slug)
    seen_before = await company_has_jobs(pool, provider, slug)
    inserted = await insert_new_jobs(pool, jobs)

    if not seen_before:
        logger.info("%s/%s: baseline of %d jobs stored", provider, slug, len(jobs))
        return []

    logger.info("%s/%s: %d fetched, %d new", provider, slug, len(jobs), len(inserted))
    return inserted


async def scout_once(
    pool: AsyncConnectionPool, client: httpx.AsyncClient, settings: Settings
) -> NewJobs:
    slugs_by_provider = {
        "greenhouse": settings.greenhouse_slugs,
        "lever": settings.lever_slugs,
        "ashby": settings.ashby_slugs,
    }
    targets = [
        (provider, slug)
        for provider, slugs in slugs_by_provider.items()
        if provider in FETCHERS
        for slug in slugs
    ]

    results = await asyncio.gather(
        *(scout_company(pool, client, p, s) for p, s in targets),
        return_exceptions=True,
    )

    new: NewJobs = []
    for (provider, slug), result in zip(targets, results):
        if isinstance(result, Exception):
            logger.error("%s/%s failed: %r", provider, slug, result)
        else:
            new.extend(result)
    return new
