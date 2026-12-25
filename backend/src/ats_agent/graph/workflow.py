from collections.abc import Callable
from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ats_agent.graph.state import AgentState

MAX_DRAFT_ATTEMPTS = 2

# Learning scaffold: records which stub nodes ran. Delete in a later brick.
TRACE: list[str] = []


async def stub_prefilter(state: AgentState) -> dict:
    TRACE.append("prefilter")
    return {"fit_score": state.get("fit_score", 90)}


async def stub_deep_analyze(state: AgentState) -> dict:
    TRACE.append("deep_analyze")
    return {
        "brief": "stub brief",
        "drafted_answers": {"why_us": "stub answer"},
        "draft_attempts": state.get("draft_attempts", 0) + 1,
    }


async def stub_verify(state: AgentState) -> dict:
    return {"faithfulness_report": []}


async def notify_user(state: AgentState) -> dict:
    TRACE.append("notify_user")  # side effects (Telegram) will live HERE
    return {}


async def approval_gate(state: AgentState) -> dict:
    TRACE.append("approval_gate")
    # No side effects here: on resume this node re-runs from line 1.
    decision = interrupt(
        {
            "job_id": state["job_id"],
            "brief": state["brief"],
            "answers": state["drafted_answers"],
        }
    )
    return {"decision": decision}


async def autofill(state: AgentState) -> dict:
    TRACE.append("autofill")
    return {"fill_result": "stub-filled", "fill_attempts": 1}


def make_route_after_prefilter(threshold: int):
    def route(state: AgentState) -> Literal["continue", "stop"]:
        return "continue" if state["fit_score"] >= threshold else "stop"

    return route


def route_after_verify(state: AgentState) -> Literal["ok", "retry", "give_up"]:
    if not state.get("faithfulness_report"):
        return "ok"
    if state.get("draft_attempts", 0) < MAX_DRAFT_ATTEMPTS:
        return "retry"
    return "give_up"


def route_after_decision(state: AgentState) -> Literal["approve", "reject"]:
    return "approve" if state["decision"] == "APPROVE" else "reject"


def build_graph(
    checkpointer,
    prefilter: Callable = stub_prefilter,
    deep_analyze: Callable = stub_deep_analyze,
    verify: Callable = stub_verify,
    threshold: int = 75,
):
    g = StateGraph(AgentState)
    g.add_node("prefilter", prefilter)
    g.add_node("deep_analyze", deep_analyze)
    g.add_node("verify_faithfulness", verify)
    g.add_node("notify_user", notify_user)
    g.add_node("approval_gate", approval_gate)
    g.add_node("autofill", autofill)

    g.add_edge(START, "prefilter")
    g.add_conditional_edges(
        "prefilter",
        make_route_after_prefilter(threshold),
        {"continue": "deep_analyze", "stop": END},
    )
    g.add_edge("deep_analyze", "verify_faithfulness")
    g.add_conditional_edges(
        "verify_faithfulness",
        route_after_verify,
        {"ok": "notify_user", "retry": "deep_analyze", "give_up": END},
    )
    g.add_edge("notify_user", "approval_gate")
    g.add_conditional_edges(
        "approval_gate", route_after_decision, {"approve": "autofill", "reject": END}
    )
    g.add_edge("autofill", END)

    return g.compile(checkpointer=checkpointer)
