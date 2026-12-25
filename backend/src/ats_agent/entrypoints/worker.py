import asyncio
import logging
from datetime import datetime, timezone

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from ats_agent.config import get_settings
from ats_agent.db.pool import make_pool
from ats_agent.ingestion.scout import scout_once

logger = logging.getLogger("worker")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    settings = get_settings()
    pool = make_pool(settings.database_url)
    await pool.open()

    async with httpx.AsyncClient(timeout=30) as client:

        async def tick() -> None:
            new = await scout_once(pool, client, settings)
            logger.info("tick done: %d new jobs", len(new))
            # brick 5+: start a graph run for each job in `new`

        scheduler = AsyncIOScheduler()
        scheduler.add_job(
            tick,
            "interval",
            minutes=settings.poll_interval_minutes,
            max_instances=1,   # never overlap two ticks
            coalesce=True,     # if ticks were missed, run once, not N times
            next_run_time=datetime.now(timezone.utc),  # run immediately at startup
        )
        scheduler.start()
        try:
            await asyncio.Event().wait()  # sleep forever
        finally:
            scheduler.shutdown()
            await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
