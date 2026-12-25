from ats_agent.graph.schemas import Analysis, Claim, DraftedAnswer
from ats_agent.graph.verify import verify_analysis
from ats_agent.resume import Resume, citable_items

RESUME = Resume.model_validate(
    {
        "basics": {"name": "T", "headline": "Dev", "location": "IL", "years_experience": 4},
        "skills": ["Python", "FastAPI"],
        "experience": [
            {
                "company": "Acme", "title": "Dev", "start": "2023-01",
                "bullets": ["Built a map module with Leaflet and custom backend services"],
            }
        ],
    }
)
ITEMS = citable_items(RESUME)


def analysis(claim: Claim, in_answer: bool = False) -> Analysis:
    answer_claims = [claim] if in_answer else []
    return Analysis(
        why_it_fits=[] if in_answer else [claim],
        potential_gaps=[],
        red_flags=[],
        answers=[DraftedAnswer(question="q", answer="a", claims=answer_claims)],
    )


def test_valid_claim_passes():
    c = Claim(text="Knows Python", resume_ref="skills[0]", evidence="Python")
    assert verify_analysis(analysis(c), ITEMS) == []


def test_unknown_ref_fails():
    c = Claim(text="Knows Go", resume_ref="skills[9]", evidence="Go")
    assert len(verify_analysis(analysis(c), ITEMS)) == 1


def test_evidence_not_in_item_fails():
    c = Claim(text="Knows AWS", resume_ref="skills[0]", evidence="AWS")
    assert len(verify_analysis(analysis(c), ITEMS)) == 1


def test_matching_ignores_case_and_whitespace():
    c = Claim(
        text="Built maps", resume_ref="experience[0].bullets[0]",
        evidence="built a  MAP module",
    )
    assert verify_analysis(analysis(c), ITEMS) == []


def test_claims_inside_answers_are_checked_too():
    c = Claim(text="Knows AWS", resume_ref="skills[1]", evidence="AWS")
    assert len(verify_analysis(analysis(c, in_answer=True), ITEMS)) == 1
