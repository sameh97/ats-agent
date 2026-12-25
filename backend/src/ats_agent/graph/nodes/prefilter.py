import html
import re

from psycopg_pool import AsyncConnectionPool

from ats_agent.db.repo import get_job_for_scoring, record_prefilter
from ats_agent.graph.schemas import Extraction
from ats_agent.graph.state import AgentState
from ats_agent.resume import Resume

MAX_DESCRIPTION_CHARS = 12_000

SYSTEM_PROMPT = """You screen job postings for one candidate.
You get the candidate's resume as JSON and one job posting.
Extract the requested fields from the POSTING, then score fit from 0 to 100
by comparing the posting to the RESUME only.
Rules:
- Judge only on skills and experience that appear in the resume. Never assume
  the candidate has a skill that is not listed.
- Penalize a clear mismatch in seniority, location, or core tech stack.
- 75+ means worth the candidate's time to read. Below 50 means a clear mismatch.
"""


def html_to_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw)  # drop tags
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def build_user_message(resume: Resume, job: dict) -> str:
    description = html_to_text(job["description"])[:MAX_DESCRIPTION_CHARS]
    return (
        f"RESUME:\n{resume.model_dump_json(exclude={"basics": {"email", "phone", "linkedin"}})}\n\n"
        f"JOB TITLE: {job['title']}\n"
        f"JOB LOCATION: {job['location'] or 'not stated'}\n"
        f"JOB DESCRIPTION:\n{description}"
    )


def make_prefilter(
    pool: AsyncConnectionPool, extractor, resume: Resume, threshold: int
):
    """Build the node. `extractor` is any object with `async ainvoke(messages)`
    that returns an Extraction (a structured-output LLM, or a fake in tests)."""

    async def prefilter(state: AgentState) -> dict:
        job = await get_job_for_scoring(pool, state["job_id"])
        if job is None:
            raise ValueError(f"job {state['job_id']} not found")

        result: Extraction = await extractor.ainvoke(
            [("system", SYSTEM_PROMPT), ("human", build_user_message(resume, job))]
        )
        await record_prefilter(pool, state["job_id"], result.fit_score, threshold)
        return {"fit_score": result.fit_score, "extraction": result.model_dump()}

    return prefilter
