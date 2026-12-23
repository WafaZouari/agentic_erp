import os

from app.services import stock_service, transfer_service


def _role() -> str:
    # Set on the SERVER, never taken from the model or the user's message.
    return os.getenv("ERP_ROLE", "clerk")


def register(mcp):
    @mcp.tool()
    def search_products(query: str) -> dict:
        """Find product IDs by product name, for example "laptop"."""
        return {"products": stock_service.search_products(query)}

    @mcp.tool()
    def get_stock_level(product_id: str) -> dict:
        """Get stock of a product ID (like P-100), per warehouse and total."""
        total = stock_service.get_stock(product_id)
        if total is None:
            return {"error": f"Product {product_id} not found"}
        return {
            "product_id": total.product_id,
            "product_name": total.product_name,
            "total_available": total.available_quantity,
            "warehouses": [
                {"warehouse": i.warehouse, "quantity": i.quantity,
                 "reserved_quantity": i.reserved_quantity,
                 "available_quantity": i.available_quantity}
                for i in stock_service.get_locations(product_id)
            ],
        }

    @mcp.tool()
    def draft_stock_transfer(
        product_id: str, source: str, destination: str, quantity: int
    ) -> dict:
        """Prepare a stock transfer between warehouses. Does not execute it."""
        try:
            return transfer_service.draft_transfer(
                _role(), product_id=product_id, source=source,
                destination=destination, quantity=quantity,
            )
        except (PermissionError, ValueError) as error:
            return {"error": str(error)}

    @mcp.tool()
    def list_pending_stock_transfers() -> dict:
        """List stock-transfer drafts awaiting manager approval."""
        return {"transfers": transfer_service.list_pending_transfers()}

    @mcp.tool()
    def commit_stock_transfer(transfer_id: int, confirmed: bool = False) -> dict:
        """Execute a drafted transfer. Called by the application only."""
        try:
            return transfer_service.commit_transfer(_role(), transfer_id, confirmed)
        except (PermissionError, ValueError) as error:
            return {"error": str(error)}
