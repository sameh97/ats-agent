from typing import Protocol

import httpx

from ats_agent.models import NormalizedJob


class JobFetcher(Protocol):
    async def __call__(
        self, client: httpx.AsyncClient, slug: str
    ) -> list[NormalizedJob]: ...