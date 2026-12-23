"""Replay fixed questions against the real model and score them."""

import os

import anyio
from mcp import Client

from ai.graph import build_graph
from ai.llm_client import LLMClient
from ai.tracing import traced_ask

# question, expected route, tool that must be called, text expected in answer
CASES = [
    ("How many laptops are available?", "stock", "get_stock_level", ""),
    ("What is the stock of P-200?", "stock", "get_stock_level", "100"),
    ("Is P-999 available?", "stock", "get_stock_level", "not"),
    ("Can we fulfill order O-1002?", "orders", "get_order", "cannot"),
    ("What is the weather today?", "other", None, ""),
]


async def main() -> None:
    llm = LLMClient()
    url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    passed = 0
    async with Client(url) as mcp_client:
        graph = build_graph(llm, mcp_client)
        for question, route, tool, text in CASES:
            state = await traced_ask(graph, question, [])
            used = [s["tool"] for s in state["trace"]]
            ok = (state["route"] == route
                  and (tool in used if tool else not used)
                  and text in state["answer"].lower())
            passed += ok
            print("PASS" if ok else "FAIL", question, state["route"], used)
    print(f"{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    anyio.run(main)
