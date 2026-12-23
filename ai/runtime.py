"""The tool-calling loop shared by every agent."""
import json

MAX_TOOL_ROUNDS = 5


async def call_tool(mcp_client, name: str, arguments: dict) -> dict:
    try:
        result = await mcp_client.call_tool(name, arguments)
        text = "".join(b.text for b in result.content if b.type == "text")
        if result.is_error:
            return {"error": text}
        return result.structured_content or json.loads(text)
    except Exception as error:
        return {"error": str(error)}


async def run_agent(llm, mcp_client, system_prompt: str, allowed: set[str],
                    question: str, history: list,
                    follow_up: dict[str, str] | None = None
                    ) -> tuple[str, list]:
    """Return (answer, trace of tool calls). The agent sees only `allowed`.

    follow_up maps a tool to the tool that must come next, e.g.
    {"search_products": "get_stock_level"}. If the model stops right after
    the first tool, it is told once to continue.
    """
    follow_up = follow_up or {}
    listed = await mcp_client.list_tools()
    tools = [
        {"type": "function", "function": {
            "name": t.name, "description": t.description or "",
            "parameters": t.input_schema}}
        for t in listed.tools if t.name in allowed
    ]
    messages = [{"role": "system", "content": system_prompt}, *history,
                {"role": "user", "content": question}]
    trace: list = []
    nudged = False
    for _ in range(MAX_TOOL_ROUNDS):
        reply = await llm.chat(messages, tools)
        messages.append(reply)
        if not reply.tool_calls:
            last = trace[-1] if trace else None
            expected = follow_up.get(last["tool"]) if last else None
            called = {step["tool"] for step in trace}
            if (expected and expected not in called and not nudged
                    and "error" not in last["result"]
                    and any(last["result"].values())):
                nudged = True
                messages.append({
                    "role": "user",
                    "content": (f"Do not ask me for IDs. Call {expected} now, "
                                f"using the data returned by {last['tool']}."),
                })
                continue
            return reply.content, trace
        for call in reply.tool_calls:
            name = call.function.name
            arguments = dict(call.function.arguments)
            if name in allowed:
                output = await call_tool(mcp_client, name, arguments)
            else:  # enforced in code, not only in the prompt
                output = {"error": f"Tool {name} is not allowed"}
            trace.append({"tool": name, "args": arguments, "result": output})
            messages.append({"role": "tool", "tool_name": name,
                             "content": json.dumps(output)})
    return "Sorry, I could not finish this request.", trace