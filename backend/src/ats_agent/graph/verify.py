import re

from ats_agent.graph.schemas import Analysis, Claim


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def verify_claims(claims: list[Claim], items: dict[str, str]) -> list[str]:
    problems: list[str] = []
    for c in claims:
        source = items.get(c.resume_ref)
        if source is None:
            problems.append(f"unknown resume_ref {c.resume_ref!r} in claim: {c.text!r}")
        elif not c.evidence.strip():
            problems.append(f"empty evidence for {c.resume_ref}: {c.text!r}")
        elif _norm(c.evidence) not in _norm(source):
            problems.append(
                f"evidence {c.evidence!r} is not in {c.resume_ref} ({source!r})"
            )
    return problems


def verify_analysis(analysis: Analysis, items: dict[str, str]) -> list[str]:
    claims = list(analysis.why_it_fits)
    for answer in analysis.answers:
        claims.extend(answer.claims)
    return verify_claims(claims, items)
