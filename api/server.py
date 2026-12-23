import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from mcp import Client
from pydantic import BaseModel, Field

from ai.graph import build_graph, pending_drafts
from ai.llm_client import LLMClient
from ai.runtime import call_tool
from ai.tracing import traced_ask

app = FastAPI(title="ERP AI Assistant")
llm = LLMClient()
MCP_URLS = {
    "clerk": os.getenv("MCP_SERVER_URL_CLERK", "http://127.0.0.1:8003/mcp"),
    "manager": os.getenv("MCP_SERVER_URL_MANAGER", "http://127.0.0.1:8002/mcp"),
}
DEMO_ACCOUNTS = {
    "clerk": {
        "id": "clerk",
        "name": "Clerk",
        "role": "clerk",
        "permissions": [
            "Read stock and order information",
            "Prepare stock-transfer drafts",
            "Ask HR and finance policy questions",
        ],
    },
    "manager": {
        "id": "manager",
        "name": "Manager",
        "role": "manager",
        "permissions": [
            "Read stock and order information",
            "Prepare stock-transfer drafts",
            "Execute pending stock transfers",
            "Ask HR and finance policy questions",
        ],
    },
}


@dataclass
class DemoSession:
    account_id: str
    history: list = field(default_factory=list)


sessions: dict[str, DemoSession] = {}


class LoginRequest(BaseModel):
    account_id: Literal["clerk", "manager"]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


def require_session(authorization: str | None) -> tuple[str, DemoSession]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in with a demo account to continue")
    session_id = authorization.removeprefix("Bearer ").strip()
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(401, "Demo session expired; sign in again")
    return session_id, session


@app.get("/api/accounts")
async def list_accounts():
    return {"accounts": list(DEMO_ACCOUNTS.values())}


@app.post("/api/login")
async def login(request: LoginRequest):
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = DemoSession(account_id=request.account_id)
    return {
        "session_id": session_id,
        "account": DEMO_ACCOUNTS[request.account_id],
    }


@app.post("/api/logout")
async def logout(authorization: str | None = Header(default=None)):
    session_id, _ = require_session(authorization)
    sessions.pop(session_id)
    return {"ok": True}


@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    authorization: str | None = Header(default=None),
):
    _, session = require_session(authorization)
    account = DEMO_ACCOUNTS[session.account_id]
    try:
        async with Client(MCP_URLS[account["role"]]) as mcp_client:
            graph = build_graph(llm, mcp_client)
            state = await traced_ask(graph, request.message, session.history)
    except Exception as error:
        raise HTTPException(503, f"Assistant unavailable: {error!r}") from error
    return {
        "answer": state["answer"],
        "route": state["route"],
        "drafts": pending_drafts(state),
    }


@app.get("/api/transfers/pending")
async def pending_transfers(authorization: str | None = Header(default=None)):
    _, session = require_session(authorization)
    role = DEMO_ACCOUNTS[session.account_id]["role"]
    try:
        async with Client(MCP_URLS[role]) as mcp_client:
            return await call_tool(mcp_client, "list_pending_stock_transfers", {})
    except Exception as error:
        raise HTTPException(503, f"ERP service unavailable: {error!r}") from error


@app.post("/api/transfers/{transfer_id}/commit")
async def commit(
    transfer_id: int,
    authorization: str | None = Header(default=None),
):
    _, session = require_session(authorization)
    role = DEMO_ACCOUNTS[session.account_id]["role"]
    try:
        async with Client(MCP_URLS[role]) as mcp_client:
            result = await call_tool(
                mcp_client,
                "commit_stock_transfer",
                {"transfer_id": transfer_id, "confirmed": True},
            )
    except Exception as error:
        raise HTTPException(503, f"ERP service unavailable: {error!r}") from error
    if "error" in result:
        raise HTTPException(403, result["error"])
    return result


# Serve the built React app when it exists (Docker / production)
dist = Path(__file__).resolve().parents[1] / "web" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
