import asyncio
import sys

from ats_agent.config import get_settings
from ats_agent.db.pool import make_pool
from ats_agent.graph.nodes.prefilter import make_prefilter
from ats_agent.graph.schemas import Extraction
from ats_agent.llm import make_extractor
from ats_agent.resume import load_resume


async def main(keyword: str | None) -> None:
    s = get_settings()
    pool = make_pool(s.database_url)
    await pool.open()

    extractor = make_extractor(s, Extraction)
    node = make_prefilter(
        pool, extractor, load_resume(s.master_resume_path), s.fit_threshold
    )

    query = "SELECT id, title FROM jobs WHERE fit_score IS NULL"
    params: tuple = ()
    if keyword:
        query += " AND title ILIKE %s"
        params = (f"%{keyword}%",)
    query += " ORDER BY random() LIMIT 5"

    async with pool.connection() as conn:
        cur = await conn.execute(query, params)
        rows = await cur.fetchall()

    if not rows:
        print("no unscored jobs match")
    for job_id, title in rows:
        out = await node({"job_id": job_id})
        print(f"{out['fit_score']:>3}  {title}")
        print(f"     {out['extraction']['reasoning']}\n")

    await pool.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else None))
