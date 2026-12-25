import json
from pathlib import Path

import httpx
import respx

from ats_agent.ingestion.greenhouse import BASE_URL, fetch_jobs, parse_job

FIXTURE = Path(__file__).parent / "fixtures" / "greenhouse_stripe.json"


def load_fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_parse_job_maps_fields():
    raw = load_fixture()["jobs"][0]

    job = parse_job("stripe", raw)

    assert job.ats_provider == "greenhouse"
    assert job.company_slug == "stripe"
    assert job.external_id == str(raw["id"])
    assert job.title == raw["title"]
    assert "&lt;" not in job.description  # was unescaped


@respx.mock
async def test_fetch_jobs_returns_normalized_jobs():
    data = load_fixture()
    respx.get(BASE_URL.format(slug="stripe")).mock(
        return_value=httpx.Response(200, json=data)
    )

    async with httpx.AsyncClient() as client:
        jobs = await fetch_jobs(client, "stripe")

    assert len(jobs) == len(data["jobs"])


@respx.mock
async def test_fetch_jobs_raises_on_unknown_slug():
    respx.get(BASE_URL.format(slug="nope")).mock(return_value=httpx.Response(404))

    async with httpx.AsyncClient() as client:
        try:
            await fetch_jobs(client, "nope")
        except httpx.HTTPStatusError:
            return
    raise AssertionError("expected HTTPStatusError")