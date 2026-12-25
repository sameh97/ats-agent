import pytest
from pydantic import ValidationError

from ats_agent.models import NormalizedJob


def make_job(**overrides):
    data = dict(
        ats_provider="greenhouse",
        company_slug="stripe",
        external_id="123",
        title="Backend Engineer",
        url="https://example.com/job",
        apply_url="https://example.com/job#app",
        raw={},
    )
    return NormalizedJob(**{**data, **overrides})


def test_minimal_job_is_valid():
    job = make_job()
    assert job.location is None
    assert job.published_at is None
    assert job.description == ""


def test_unknown_provider_rejected():
    with pytest.raises(ValidationError):
        make_job(ats_provider="linkedin")