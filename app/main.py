from fastapi import FastAPI, HTTPException

from app.services.stock_service import get_stock


app = FastAPI(
    title="ERP AI Assistant API",
    description="Mock ERP API for our AI Engineering project",
    version="0.1.0",
)


@app.get("/")
def home():
    return {"message": "Welcome to the ERP AI Assistant API"}


@app.get("/stock/{product_id}")
def read_stock(product_id: str):
    stock_item = get_stock(product_id)

    if stock_item is None:
        raise HTTPException(
            status_code=404,
            detail=f"Product {product_id} not found",
        )

    return {
        "product_id": stock_item.product_id,
        "product_name": stock_item.product_name,
        "warehouse": stock_item.warehouse,
        "quantity": stock_item.quantity,
        "reserved_quantity": stock_item.reserved_quantity,
        "available_quantity": stock_item.available_quantity,
    }