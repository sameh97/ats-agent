import pytest

from ats_agent.db.repo import insert_new_jobs
from ats_agent.graph.nodes.prefilter import html_to_text, make_prefilter
from ats_agent.graph.schemas import Extraction
from ats_agent.models import NormalizedJob
from ats_agent.resume import Resume

RESUME = Resume.model_validate(
    {
        "basics": {"name": "T", "headline": "Dev", "location": "IL", "years_experience": 5},
        "skills": ["Python"],
        "experience": [
            {"company": "A", "title": "Dev", "start": "2020-01", "bullets": ["x"]}
        ],
    }
)


class FakeExtractor:
    def __init__(self, score: int):
        self.score = score
        self.calls: list = []

    async def ainvoke(self, messages):
        self.calls.append(messages)
        return Extraction(title="Dev", reasoning="because", fit_score=self.score)


async def seed_job(pool) -> int:
    job = NormalizedJob(
        ats_provider="greenhouse", company_slug="acme", external_id="1",
        title="Python Dev", description="<p>We use &amp; love Python</p>",
        url="https://x", apply_url="https://x", raw={},
    )
    ((job_id, _),) = await insert_new_jobs(pool, [job])
    return job_id


async def status_of(pool, job_id):
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT fit_score, status FROM jobs WHERE id=%s", (job_id,)
        )
        return await cur.fetchone()


async def test_high_score_keeps_job_new(pool):
    job_id = await seed_job(pool)
    node = make_prefilter(pool, FakeExtractor(88), RESUME, threshold=75)

    out = await node({"job_id": job_id})

    assert out["fit_score"] == 88
    assert await status_of(pool, job_id) == (88, "new")


async def test_low_score_marks_filtered_out(pool):
    job_id = await seed_job(pool)
    node = make_prefilter(pool, FakeExtractor(40), RESUME, threshold=75)

    await node({"job_id": job_id})

    assert await status_of(pool, job_id) == (40, "filtered_out")


async def test_prompt_contains_clean_text_and_resume(pool):
    job_id = await seed_job(pool)
    fake = FakeExtractor(80)
    await make_prefilter(pool, fake, RESUME, 75)({"job_id": job_id})

    human_message = fake.calls[0][1][1]
    assert "We use & love Python" in human_message
    assert "<p>" not in human_message
    assert '"skills":["Python"]' in human_message


async def test_unknown_job_raises(pool):
    node = make_prefilter(pool, FakeExtractor(80), RESUME, 75)
    with pytest.raises(ValueError):
        await node({"job_id": 999999})


def test_html_to_text():
    assert html_to_text("<div>a&nbsp;<b>b</b></div>") == "a b"
