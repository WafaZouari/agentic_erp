import os

import anyio
from mcp import Client

from ai.graph import build_graph, pending_drafts
from ai.llm_client import LLMClient
from ai.runtime import call_tool
from ai.tracing import traced_ask


async def main() -> None:
    llm = LLMClient()
    url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    history: list = []

    async with Client(url) as mcp_client:
        graph = build_graph(llm, mcp_client)
        print("ERP assistant ready. Type 'exit' to quit.")
        while True:
            question = input("\nYou: ").strip()
            if question.lower() in {"exit", "quit"}:
                break
            if not question:
                continue
            try:
                state = await traced_ask(graph, question, history)
            except Exception as error:
                print(f"Error: {error}")
                continue
            print(f"[route: {state['route']}]")
            print(f"Assistant: {state['answer']}")

            # The human confirms; the model never calls commit.
            for draft in pending_drafts(state):
                print(f"Draft: {draft}")
                if input("Execute this transfer? (yes/no) ").strip().lower() == "yes":
                    print(await call_tool(mcp_client, "commit_stock_transfer", {
                        "transfer_id": draft["transfer_id"], "confirmed": True}))


if __name__ == "__main__":
    anyio.run(main)
