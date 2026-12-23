from pydantic import BaseModel, Field

from app.db import connect

ROLES_CAN_DRAFT = {"clerk", "manager"}
ROLES_CAN_COMMIT = {"manager"}


class TransferRequest(BaseModel):
    product_id: str = Field(pattern=r"^P-\d+$")
    source: str = Field(min_length=2)
    destination: str = Field(min_length=2)
    quantity: int = Field(gt=0)


def _available(db, product_id: str, warehouse: str) -> int:
    row = db.execute(
        "SELECT quantity - reserved_quantity FROM stock "
        "WHERE product_id = ? AND warehouse = ?",
        (product_id, warehouse),
    ).fetchone()
    return row[0] if row else 0


def draft_transfer(role: str, **data) -> dict:
    """Record a proposal. Stock is NOT modified."""
    if role not in ROLES_CAN_DRAFT:
        raise PermissionError(f"Role '{role}' cannot draft transfers")
    req = TransferRequest(**data)
    source, destination = req.source.title(), req.destination.title()
    if source == destination:
        raise ValueError("Source and destination must be different")
    with connect() as db:
        available = _available(db, req.product_id, source)
        if req.quantity > available:
            raise ValueError(f"Only {available} units available in {source}")
        cursor = db.execute(
            "INSERT INTO transfers (product_id, source, destination, quantity)"
            " VALUES (?, ?, ?, ?)",
            (req.product_id, source, destination, req.quantity),
        )
        return {
            "transfer_id": cursor.lastrowid, "status": "draft",
            "product_id": req.product_id, "source": source,
            "destination": destination, "quantity": req.quantity,
        }


def list_pending_transfers() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT id, product_id, source, destination, quantity, status "
            "FROM transfers WHERE status = 'draft' ORDER BY id"
        ).fetchall()
    return [
        {
            "transfer_id": row["id"],
            "product_id": row["product_id"],
            "source": row["source"],
            "destination": row["destination"],
            "quantity": row["quantity"],
            "status": row["status"],
        }
        for row in rows
    ]


def commit_transfer(role: str, transfer_id: int, confirmed: bool) -> dict:
    """Execute a draft. Needs the right role AND explicit confirmation."""
    if role not in ROLES_CAN_COMMIT:
        raise PermissionError(f"Role '{role}' cannot commit transfers")
    if not confirmed:
        raise PermissionError("Explicit confirmation is required")
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")  # lock: no double commit
        t = db.execute(
            "SELECT * FROM transfers WHERE id = ?", (transfer_id,)
        ).fetchone()
        if t is None or t["status"] != "draft":
            raise ValueError("No draft transfer with this id")
        if t["quantity"] > _available(db, t["product_id"], t["source"]):
            raise ValueError("Not enough stock any more")
        db.execute(
            "UPDATE stock SET quantity = quantity - ? "
            "WHERE product_id = ? AND warehouse = ?",
            (t["quantity"], t["product_id"], t["source"]),
        )
        db.execute(
            "INSERT INTO stock SELECT product_id, product_name, ?, ?, 0 "
            "FROM stock WHERE product_id = ? AND warehouse = ? "
            "ON CONFLICT (product_id, warehouse) "
            "DO UPDATE SET quantity = quantity + excluded.quantity",
            (t["destination"], t["quantity"], t["product_id"], t["source"]),
        )
        db.execute(
            "UPDATE transfers SET status = 'committed' WHERE id = ?",
            (transfer_id,),
        )
    return {"transfer_id": transfer_id, "status": "committed"}
