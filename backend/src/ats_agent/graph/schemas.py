from pydantic import BaseModel, Field


class Extraction(BaseModel):
    # Field order matters: the model writes fields in this order, so
    # "reasoning" comes BEFORE "fit_score" and the score follows the thinking.
    title: str
    location: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    experience_years: int | None = Field(
        default=None, description="Minimum years required, if stated"
    )
    reasoning: str = Field(description="2-3 sentences comparing the job to the resume")
    fit_score: int = Field(ge=0, le=100)


class Claim(BaseModel):
    text: str = Field(description="One factual statement about the candidate")
    resume_ref: str = Field(
        description="Exact ref copied from the resume list, e.g. skills[3]"
    )
    evidence: str = Field(description="Words copied exactly from that resume item")


class DraftedAnswer(BaseModel):
    question: str
    answer: str = Field(description="First person, 3-5 sentences, only supported facts")
    claims: list[Claim] = Field(
        description="Every factual statement used in the answer, with evidence"
    )


class Analysis(BaseModel):
    why_it_fits: list[Claim] = Field(description="1-3 reasons, each with evidence")
    potential_gaps: list[str] = Field(description="1-3 requirements the resume lacks")
    red_flags: list[str] = Field(description="Concerns about the job; empty if none")
    answers: list[DraftedAnswer]
