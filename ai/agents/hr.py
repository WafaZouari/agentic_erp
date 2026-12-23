from ai.agents.documents import run_for_domain


async def run(llm, mcp_client, question: str, history: list):
    return await run_for_domain(
        llm, mcp_client, question, "HR policy", source="hr_policy.md"
    )
