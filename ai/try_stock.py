import os
import time

import anyio
from mcp import Client

from ai.agents import stock
from ai.llm_client import LLMClient


async def main() -> None:
    llm = LLMClient()
    url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    async with Client(url) as mcp_client:
        for attempt in (1, 2):  # run 1 includes model loading, run 2 does not
            start = time.perf_counter()
            answer, trace = await stock.run(
                llm, mcp_client, "How many laptops are available?", [])
            elapsed = time.perf_counter() - start
            print(f"--- run {attempt}: {elapsed:.1f}s, "
                  f"{len(trace)} tool call(s)")
            print([step["tool"] for step in trace])
            print(answer)


if __name__ == "__main__":
    anyio.run(main)