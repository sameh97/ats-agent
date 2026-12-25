from ats_agent.graph.schemas import Analysis
from ats_agent.graph.state import AgentState
from ats_agent.graph.verify import verify_analysis
from ats_agent.resume import Resume, citable_items


def make_verify(resume: Resume):
    items = citable_items(resume)

    async def verify_faithfulness(state: AgentState) -> dict:
        analysis = Analysis.model_validate(state["analysis"])
        return {"faithfulness_report": verify_analysis(analysis, items)}

    return verify_faithfulness
