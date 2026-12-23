import importlib
import os
import pkgutil

from dotenv import load_dotenv

load_dotenv()

from mcp.server import MCPServer

import mcp_servers.tools

mcp = MCPServer("erp")

# Every file in mcp_servers/tools/ with a register(mcp) function is loaded,
# so later phases add tools without editing this file.
for module in pkgutil.iter_modules(mcp_servers.tools.__path__):
    importlib.import_module(f"mcp_servers.tools.{module.name}").register(mcp)

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host=os.getenv("MCP_HOST", "127.0.0.1"),
        port=int(os.getenv("MCP_PORT", "8000")),
    )
