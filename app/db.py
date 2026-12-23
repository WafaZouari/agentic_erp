import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_FILE = Path(os.getenv("ERP_DB", str(DATA_DIR / "erp.db")))

SCHEMA = """
CREATE TABLE IF NOT EXISTS stock (
    product_id TEXT, product_name TEXT, warehouse TEXT,
    quantity INTEGER CHECK (quantity >= 0),
    reserved_quantity INTEGER,
    PRIMARY KEY (product_id, warehouse)
);
CREATE TABLE IF NOT EXISTS transfers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT, source TEXT, destination TEXT, quantity INTEGER,
    status TEXT DEFAULT 'draft'
);
"""


@contextmanager
def connect():
    """Open the database, create it on first use, commit or roll back."""
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    try:
        connection.executescript(SCHEMA)
        if connection.execute("SELECT COUNT(*) FROM stock").fetchone()[0] == 0:
            rows = json.loads((DATA_DIR / "mock_stock.json").read_text("utf-8"))
            connection.executemany(
                "INSERT INTO stock VALUES (:product_id, :product_name,"
                " :warehouse, :quantity, :reserved_quantity)",
                rows,
            )
            connection.commit()
        with connection:
            yield connection
    finally:
        connection.close()
