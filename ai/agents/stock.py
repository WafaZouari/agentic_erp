from pydantic import BaseModel

from ai.runtime import run_agent

TOOLS = {"search_products", "get_stock_level", "draft_stock_transfer"}

PROMPT = """You are the Stock agent of an ERP.
- The user never knows product IDs. NEVER ask the user for an ID.
- For a question about stock of a named product, do two tool calls in a row,
  without writing anything in between:
  1. search_products with the product name to get its product_id,
  2. get_stock_level with that product_id.
  Only answer after get_stock_level has returned. Never guess numbers.
- To move stock, call draft_stock_transfer. A draft is NOT executed: say that
  it waits for confirmation.
- If a tool returns an error, explain it.
Answer in one or two short sentences."""


class StockAnswer(BaseModel):
    answer: str
    product_ids: list[str]


async def run(llm, mcp_client, question: str, history: list):
    text, trace = await run_agent(
        llm, mcp_client, PROMPT, TOOLS, question, history,
        follow_up={"search_products": "get_stock_level"})
    # No second model call: the product IDs come straight from the trace.
    product_ids = list(dict.fromkeys(
        product["product_id"]
        for step in trace if step["tool"] == "search_products"
        for product in step["result"].get("products", [])
    ))
    data = StockAnswer(answer=text, product_ids=product_ids)
    return data.answer, trace