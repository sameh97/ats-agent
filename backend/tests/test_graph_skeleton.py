import uuid

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command

from ats_agent.graph import workflow
from ats_agent.graph.workflow import build_graph

TEST_DB = "postgresql://postgres:postgres@localhost:5432/ats_agent_test"


def new_config():
    return {"configurable": {"thread_id": f"test:{uuid.uuid4()}"}}


async def test_low_score_ends_immediately():
    workflow.TRACE.clear()
    config = new_config()
    async with AsyncPostgresSaver.from_conn_string(TEST_DB) as saver:
        await saver.setup()
        graph = build_graph(saver)
        await graph.ainvoke({"job_id": 1, "fit_score": 10}, config)
    assert workflow.TRACE == ["prefilter"]


async def test_pause_then_resume_after_restart():
    workflow.TRACE.clear()
    config = new_config()

    # "Process 1": run until the interrupt
    async with AsyncPostgresSaver.from_conn_string(TEST_DB) as saver:
        await saver.setup()
        graph = build_graph(saver)
        await graph.ainvoke({"job_id": 1}, config)
        snapshot = await graph.aget_state(config)
        assert snapshot.next == ("approval_gate",)

    # "Process 2": new connection, new graph object = simulated restart
    async with AsyncPostgresSaver.from_conn_string(TEST_DB) as saver:
        graph = build_graph(saver)
        result = await graph.ainvoke(Command(resume="APPROVE"), config)

    assert result["fill_result"] == "stub-filled"
    assert workflow.TRACE.count("notify_user") == 1
    assert workflow.TRACE.count("approval_gate") == 2  # ran, paused, re-ran


async def test_reject_ends_without_autofill():
    workflow.TRACE.clear()
    config = new_config()
    async with AsyncPostgresSaver.from_conn_string(TEST_DB) as saver:
        await saver.setup()
        graph = build_graph(saver)
        await graph.ainvoke({"job_id": 1}, config)
        await graph.ainvoke(Command(resume="REJECT"), config)
    assert "autofill" not in workflow.TRACE