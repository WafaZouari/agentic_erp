"""Talks to the local Ollama server. Knows nothing about MCP or the ERP."""
import os
from pathlib import Path

from dotenv import load_dotenv
from ollama import AsyncClient

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class LLMClient:
    def __init__(self) -> None:
        self.model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
        self.num_ctx = int(os.getenv("OLLAMA_NUM_CTX", "4096"))
        self.client = AsyncClient(
            host=os.getenv("OLLAMA_HOST", "http://localhost:11434")
        )

    async def chat(self, messages: list, tools: list | None = None,
                   schema: dict | None = None):
        """schema: a JSON schema the reply must follow (structured output)."""
        response = await self.client.chat(
            model=self.model,
            messages=messages,
            tools=tools,
            format=schema,
            keep_alive="30m",  # keep the model in memory between runs
            options={"temperature": 0, "num_ctx": self.num_ctx,
                     "num_predict": 256},
        )
        return response.message