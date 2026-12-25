from psycopg_pool import AsyncConnectionPool

from ats_agent.db.repo import get_job_for_scoring
from ats_agent.graph.nodes.prefilter import MAX_DESCRIPTION_CHARS, html_to_text
from ats_agent.graph.schemas import Analysis
from ats_agent.graph.state import AgentState
from ats_agent.resume import Resume, citable_items

QUESTIONS = [
    "Why are you interested in this role?",
    "Describe your most relevant experience for this role.",
]

SYSTEM_PROMPT = """You help a candidate apply for one job.
You get RESUME ITEMS, each on a line like "[skills[3]] FastAPI", and a job posting.

Hard rules:
- Every claim about the candidate needs a resume_ref copied exactly from the
  brackets, and evidence copied word for word from that item.
- Never state a skill, employer, number, or achievement that is not in the items.
- Do not invent metrics. If the resume gives none, give none.
- potential_gaps and red_flags are about the job's requirements, not the candidate's
  achievements. Name real gaps honestly.
- Answers are in first person, plain and specific, 3-5 sentences.
"""


def render_items(items: dict[str, str]) -> str:
    return "\n".join(f"[{ref}] {text}" for ref, text in items.items())


def render_brief(a: Analysis) -> str:
    def section(title: str, lines: list[str]) -> str:
        body = "\n".join(f"- {line}" for line in lines) or "- none"
        return f"{title}\n{body}"

    return "\n\n".join(
        [
            section("WHY IT FITS", [f"{c.text} ({c.resume_ref})" for c in a.why_it_fits]),
            section("POTENTIAL GAPS", a.potential_gaps),
            section("RED FLAGS", a.red_flags),
        ]
    )


def build_message(items, job, questions, problems) -> str:
    description = html_to_text(job["description"])[:MAX_DESCRIPTION_CHARS]
    msg = (
        f"RESUME ITEMS:\n{render_items(items)}\n\n"
        f"JOB TITLE: {job['title']}\n"
        f"JOB LOCATION: {job['location'] or 'not stated'}\n"
        f"JOB DESCRIPTION:\n{description}\n\n"
        "QUESTIONS TO ANSWER:\n" + "\n".join(f"- {q}" for q in questions)
    )
    if problems:
        msg += (
            "\n\nYOUR PREVIOUS DRAFT FAILED VERIFICATION. Fix every problem:\n"
            + "\n".join(f"- {p}" for p in problems)
        )
    return msg


def make_deep_analyze(
    pool: AsyncConnectionPool, extractor, resume: Resume, questions=QUESTIONS
):
    items = citable_items(resume)

    async def deep_analyze(state: AgentState) -> dict:
        job = await get_job_for_scoring(pool, state["job_id"])
        if job is None:
            raise ValueError(f"job {state['job_id']} not found")

        analysis: Analysis = await extractor.ainvoke(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    build_message(
                        items, job, questions, state.get("faithfulness_report", [])
                    ),
                ),
            ]
        )
        return {
            "analysis": analysis.model_dump(),
            "brief": render_brief(analysis),
            "drafted_answers": {a.question: a.answer for a in analysis.answers},
            "draft_attempts": state.get("draft_attempts", 0) + 1,
        }

    return deep_analyze
