from pydantic import BaseModel


class StockItem(BaseModel):
    product_id: str
    product_name: str
    warehouse: str
    quantity: int
    reserved_quantity: int

    @property
    def available_quantity(self) -> int:
        return self.quantity - self.reserved_quantity