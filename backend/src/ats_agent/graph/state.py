from typing import Literal, TypedDict


class AgentState(TypedDict, total=False):
    job_id: int
    thread_id: str
    fit_score: int
    brief: str
    drafted_answers: dict[str, str]
    decision: Literal["APPROVE", "REJECT"]
    fill_attempts: int
    fill_result: str

    analysis: dict
    faithfulness_report: list[str]
    draft_attempts: int