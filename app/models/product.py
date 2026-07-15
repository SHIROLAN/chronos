from dataclasses import dataclass
from datetime import datetime


@dataclass
class Product:
    product_id: str = ""
    name: str = ""
    description: str = ""
    price: float = 0.0
    stock: int = 0
    category: str = ""
    status: str = "active"
    version: int = 1
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
