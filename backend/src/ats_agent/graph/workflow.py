

from typing import Literal


from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ats_agent.graph.state import AgentState


TRACE: list[str] = []





async def prefilter(state: AgentState) -> dict:
    TRACE.append("prefilter")
    return {"fit_score": state.get("fit_score", 90)}

async def deep_analyze(state: AgentState) -> dict:
    TRACE.append("deep_analyze")
    return {"brief": "stub brief", "drafted_answers": {"why_us": "stub answer"}}

async def notify_user(state: AgentState) -> dict:
    TRACE.append("notify_user")  # side effects (Telegram) will live HERE
    return {}

async def autofill(state: AgentState) -> dict:
    TRACE.append("autofill")
    return {"fill_result": "stub-filled", "fill_attempts": 1}


async def approval_gate(state: AgentState) -> dict:
    TRACE.append("approval_gate")

    decision = interrupt(
        {
            "job_id": state["job_id"],
            "brief": state["brief"],
            "answers": state["drafted_answers"],
        }
    )
    return {"decision": decision}

def route_after_prefilter(state: AgentState) -> Literal["continue", "stop"]:
    return "continue" if state["fit_score"] >= 75 else "stop"


def route_after_decision(state: AgentState) -> Literal["approve", "reject"]:
    return "approve" if state["decision"] == "APPROVE" else "reject"


def build_graph(checkpointer):
    g = StateGraph(AgentState)

    g.add_node("prefilter", prefilter)
    g.add_node("deep_analyze", deep_analyze)
    g.add_node("notify_user", notify_user)
    g.add_node("approval_gate", approval_gate)
    g.add_node("autofill", autofill)


    g.add_edge(START, "prefilter")
    g.add_conditional_edges("prefilter", route_after_prefilter, {"continue": "deep_analyze", "stop": END})

    g.add_edge("deep_analyze", "notify_user")
    g.add_edge("notify_user", "approval_gate")
    g.add_conditional_edges("approval_gate", route_after_decision, {"approve": "autofill", "reject": END})
    g.add_edge("autofill", END)

    return g.compile(checkpointer=checkpointer)



