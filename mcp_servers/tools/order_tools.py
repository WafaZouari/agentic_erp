import json

from app.db import DATA_DIR


def register(mcp):
    @mcp.tool()
    def get_order(order_id: str) -> dict:
        """Get a sales order (like O-1001) with its lines."""
        orders = json.loads((DATA_DIR / "mock_orders.json").read_text("utf-8"))
        order = orders.get(order_id.upper())
        if order is None:
            return {"error": f"Order {order_id} not found"}
        return {"order_id": order_id.upper(), **order}
