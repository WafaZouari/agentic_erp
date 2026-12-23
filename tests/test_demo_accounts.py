import asyncio

import pytest
from fastapi import HTTPException

from ai.agents import AGENTS
from api import server
from app.services import rag_service


@pytest.fixture(autouse=True)
def clear_demo_sessions():
    server.sessions.clear()
    yield
    server.sessions.clear()


@pytest.mark.parametrize("account_id", ["clerk", "manager"])
def test_login_issues_a_server_side_session(account_id):
    result = asyncio.run(server.login(server.LoginRequest(account_id=account_id)))

    assert result["account"]["id"] == account_id
    assert len(result["session_id"]) >= 32
    _, session = server.require_session(f"Bearer {result['session_id']}")
    assert session.account_id == account_id


def test_session_token_cannot_choose_a_different_account():
    server.sessions["clerk-session"] = server.DemoSession("clerk")

    _, session = server.require_session("Bearer clerk-session")

    assert session.account_id == "clerk"
    assert server.DEMO_ACCOUNTS[session.account_id]["role"] == "clerk"


def test_api_requires_a_valid_session():
    with pytest.raises(HTTPException) as missing:
        server.require_session(None)
    with pytest.raises(HTTPException) as invalid:
        server.require_session("Bearer unknown-session")

    assert missing.value.status_code == 401
    assert invalid.value.status_code == 401


@pytest.mark.parametrize(
    ("account_id", "expected_url"),
    [
        ("clerk", "http://clerk-mcp/mcp"),
        ("manager", "http://manager-mcp/mcp"),
    ],
)
def test_transfer_commit_uses_the_mcp_role_bound_to_the_session(
    account_id, expected_url, monkeypatch
):
    requested_urls = []
    tool_calls = []

    class FakeClient:
        def __init__(self, url):
            requested_urls.append(url)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    async def fake_call_tool(client, name, arguments):
        tool_calls.append((name, arguments))
        if account_id == "clerk":
            return {"error": "Role 'clerk' cannot commit transfers"}
        return {"transfer_id": arguments["transfer_id"], "status": "committed"}

    monkeypatch.setattr(server, "Client", FakeClient)
    monkeypatch.setattr(server, "call_tool", fake_call_tool)
    monkeypatch.setitem(server.MCP_URLS, "clerk", "http://clerk-mcp/mcp")
    monkeypatch.setitem(server.MCP_URLS, "manager", "http://manager-mcp/mcp")
    server.sessions["test-session"] = server.DemoSession(account_id)

    if account_id == "clerk":
        with pytest.raises(HTTPException) as denied:
            asyncio.run(server.commit(17, "Bearer test-session"))
        assert denied.value.status_code == 403
    else:
        result = asyncio.run(server.commit(17, "Bearer test-session"))
        assert result["status"] == "committed"

    assert requested_urls == [expected_url]
    assert tool_calls == [(
        "commit_stock_transfer",
        {"transfer_id": 17, "confirmed": True},
    )]


def test_router_has_hr_and_finance_specialists():
    assert "hr" in AGENTS
    assert "finance" in AGENTS


@pytest.mark.parametrize(
    ("agent", "source"),
    [
        ("hr", "hr_policy.md"),
        ("finance", "finance_policy.md"),
    ],
)
def test_policy_agents_search_only_their_own_documents(agent, source, monkeypatch):
    calls = []

    async def fake_call_tool(client, name, arguments):
        calls.append((name, arguments))
        return {"passages": []}

    class UnexpectedLLM:
        async def chat(self, *_args, **_kwargs):
            raise AssertionError("An agent should not invent an answer without passages")

    from ai.agents import documents

    monkeypatch.setattr(documents, "call_tool", fake_call_tool)
    domain_agent = AGENTS[agent][1]
    answer, trace = asyncio.run(
        domain_agent(UnexpectedLLM(), object(), "policy question", [])
    )

    assert calls == [("search_documents", {
        "query": "policy question",
        "source": source,
    })]
    assert "could not find" in answer
    assert trace[0]["tool"] == "search_documents"


def test_document_search_can_filter_to_one_policy_source(monkeypatch):
    items = [
        {"source": "hr_policy.md", "text": "Annual leave"},
        {"source": "finance_policy.md", "text": "Invoice terms"},
    ]
    monkeypatch.setattr(
        rag_service,
        "index",
        lambda: (items, [[1.0, 0.0], [0.0, 1.0]]),
    )
    monkeypatch.setattr(rag_service, "embed", lambda _texts: [[0.0, 1.0]])

    results = rag_service.search("invoice terms", source="hr_policy.md")

    assert [item["source"] for item in results] == ["hr_policy.md"]
