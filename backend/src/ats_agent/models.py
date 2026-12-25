from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


class NormalizedJob(BaseModel):
    # Identity (together these form the dedup key)
    ats_provider: Literal["greenhouse", "lever", "ashby"]
    company_slug: str
    external_id: str 
    # Content
    title: str
    description: str = ""
    url: str
    apply_url: str

    # Optional metadata
    location: str | None = None
    company_name: str | None = None
    published_at: datetime | None = None

    # Untouched provider JSON, so we can re-parse later without re-fetching
    raw: dict[str, Any]