import html
from typing import Any

import httpx

from ats_agent.models import NormalizedJob

BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"


def parse_job(slug: str, raw: dict[str, Any]) -> NormalizedJob:
    location = (raw.get("location") or {}).get("name")
    timestamp = raw.get("first_published") or raw.get("updated_at")

    return NormalizedJob(
        ats_provider="greenhouse",
        company_slug=slug,
        external_id=str(raw["id"]),  # Greenhouse sends an int
        title=raw["title"],
        description=html.unescape(raw.get("content") or ""),
        url=raw["absolute_url"],
        apply_url=raw["absolute_url"],
        location=location,
        company_name=raw.get("company_name"),
        published_at=timestamp,  # Pydantic parses ISO strings
        raw=raw,
    )


import logging

logger = logging.getLogger(__name__)


async def fetch_jobs(client: httpx.AsyncClient, slug: str) -> list[NormalizedJob]:
    response = await client.get(
        BASE_URL.format(slug=slug),
        params={"content": "true"},
    )
    response.raise_for_status()

    jobs: list[NormalizedJob] = []
    for raw in response.json()["jobs"]:
        try:
            jobs.append(parse_job(slug, raw))
        except (KeyError, ValueError) as exc:
            logger.warning("Skipping bad %s job %s: %r", slug, raw.get("id"), exc)
    return jobs