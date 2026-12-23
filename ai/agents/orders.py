"""Achat & Vente -> Stock handoff, controlled by code (no agent-to-agent chat)."""

import re

from ai.runtime import call_tool


async def run(llm, mcp_client, question: str, history: list):
    trace: list = []

    async def tool(name, args):
        result = await call_tool(mcp_client, name, args)
        trace.append({"tool": name, "args": args, "result": result})
        return result

    text = " ".join([m["content"] for m in history] + [question])
    ids = re.findall(r"O-\d+", text, re.IGNORECASE)
    if not ids:
        return "Which order? Give me its number, for example O-1001.", trace

    # Step 1, Achat & Vente: read the order (most recently mentioned one)
    order = await tool("get_order", {"order_id": ids[-1]})
    if "error" in order:
        return order["error"], trace

    # Step 2, Stock: check each line. The arithmetic is done in Python.
    report = []
    for line in order["lines"]:
        stock = await tool("get_stock_level", {"product_id": line["product_id"]})
        available = stock.get("total_available", 0)
        missing = max(line["quantity"] - available, 0)
        status = f"missing {missing}" if missing else "OK"
        report.append(f"{line['product_id']}: need {line['quantity']}, "
                      f"available {available} ({status})")
    ok = all("(OK)" in r for r in report)
    verdict = "can be fulfilled" if ok else "cannot be fully fulfilled"
    return f"Order {order['order_id']} {verdict}. " + "; ".join(report), trace
