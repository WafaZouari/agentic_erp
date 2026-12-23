from app.db import connect
from app.domain.stock import StockItem


def get_locations(product_id: str) -> list[StockItem]:
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM stock WHERE product_id = ? ORDER BY warehouse",
            (product_id.upper(),),
        ).fetchall()
    return [StockItem(**dict(row)) for row in rows]


def get_stock(product_id: str) -> StockItem | None:
    """Total over all warehouses (keeps main.py and the old tests working)."""
    locations = get_locations(product_id)
    if not locations:
        return None
    return StockItem(
        product_id=locations[0].product_id,
        product_name=locations[0].product_name,
        warehouse=", ".join(i.warehouse for i in locations),
        quantity=sum(i.quantity for i in locations),
        reserved_quantity=sum(i.reserved_quantity for i in locations),
    )


def search_products(query: str) -> list[dict]:
    """Find products by name or ID. An empty query returns every product."""
    term = query.strip().lower().rstrip("s")
    with connect() as db:
        rows = db.execute(
            "SELECT DISTINCT product_id, product_name FROM stock "
            "WHERE lower(product_name) LIKE ? OR lower(product_id) LIKE ?",
            (f"%{term}%", f"%{term}%"),
        ).fetchall()
    return [dict(row) for row in rows]
