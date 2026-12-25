import asyncio

from ats_agent.config import get_settings
from ats_agent.db.pool import make_pool
from ats_agent.graph.nodes.deep_analyze import make_deep_analyze
from ats_agent.graph.nodes.verify_faithfulness import make_verify
from ats_agent.graph.schemas import Analysis
from ats_agent.llm import make_extractor
from ats_agent.resume import load_resume


async def main() -> None:
    s = get_settings()
    pool = make_pool(s.database_url)
    await pool.open()
    resume = load_resume(s.master_resume_path)

    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT id, title, fit_score FROM jobs WHERE fit_score >= %s "
            "ORDER BY fit_score DESC LIMIT 1",
            (s.fit_threshold,),
        )
        row = await cur.fetchone()
    if row is None:
        print("no scored job above the threshold: run score_sample first")
        return
    job_id, title, score = row
    print(f"job {job_id}: {title} (score {score})\n")

    deep_analyze = make_deep_analyze(pool, make_extractor(s, Analysis), resume)
    verify = make_verify(resume)

    state: dict = {"job_id": job_id}
    for attempt in (1, 2):
        state.update(await deep_analyze(state))
        state.update(await verify(state))
        problems = state["faithfulness_report"]
        print(f"--- attempt {attempt}: {len(problems)} problems")
        for p in problems:
            print("  X", p)
        if not problems:
            break

    print("\n" + state["brief"])
    for q, a in state["drafted_answers"].items():
        print(f"\nQ: {q}\nA: {a}")
    await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
