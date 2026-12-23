"""Router + domain agents as a LangGraph graph."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ai.agents import AGENTS


class State(TypedDict, total=False):
    question: str
    history: list
    route: str
    answer: str
    trace: list


class Route(BaseModel):
    domain: str


def build_graph(llm, mcp_client):
    names = [*AGENTS, "other"]
    schema = Route.model_json_schema()
    schema["properties"]["domain"]["enum"] = names
    domains = "\n".join(f"- {n}: {d}" for n, (d, _) in AGENTS.items())

    async def router(state: State):
        messages = [
            {"role": "system", "content":
             f"Choose the domain of the user's last message.\n{domains}\n"
             "- other: anything else\nFollow-ups keep the previous domain."},
            *state["history"],
            {"role": "user", "content": state["question"]},
        ]
        reply = await llm.chat(messages, schema=schema)
        try:
            domain = Route.model_validate_json(reply.content).domain
        except ValueError:
            domain = "other"
        return {"route": domain if domain in names else "other"}

    def make_node(run):
        async def node(state: State):
            answer, trace = await run(
                llm, mcp_client, state["question"], state["history"])
            return {"answer": answer, "trace": trace}
        return node

    async def other(state: State):
        return {"answer": "I can only help with ERP questions.", "trace": []}

    graph = StateGraph(State)
    graph.add_node("router", router)
    graph.add_node("other", other)
    for name, (_, run) in AGENTS.items():
        graph.add_node(name, make_node(run))
    for name in names:
        graph.add_edge(name, END)
    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", lambda s: s["route"],
                                {n: n for n in names})
    return graph.compile()


async def ask(graph, question: str, history: list) -> State:
    """Run one turn and remember it (last 3 exchanges)."""
    state = await graph.ainvoke({"question": question, "history": list(history)})
    history += [{"role": "user", "content": question},
                {"role": "assistant", "content": state["answer"]}]
    del history[:-6]
    return state


def pending_drafts(state: State) -> list[dict]:
    return [s["result"] for s in state.get("trace", [])
            if s["tool"] == "draft_stock_transfer" and "transfer_id" in s["result"]]
