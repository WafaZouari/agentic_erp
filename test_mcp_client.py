import anyio

from mcp import Client

SERVER_URL = "http://localhost:8000/mcp"


async def main() -> None:
    async with Client(SERVER_URL) as client:
        # 1. Discovery: what does the server declare it can do?
        print("Server capabilities:")
        print(client.server_capabilities.model_dump(exclude_none=True))

        # 2. Discovery: which tools are available?
        tools = await client.list_tools()
        print("\nAvailable tools:")
        for tool in tools.tools:
            print(f"- {tool.name}: {tool.description}")

        # 3. Execution: call the tool with a valid and an invalid product id
        for product_id in ["P-100", "P-999"]:
            result = await client.call_tool(
                "get_stock_level", {"product_id": product_id}
            )
            print(f"\nResult for {product_id}:")
            print(result.structured_content or result.content)


if __name__ == "__main__":
    anyio.run(main)
