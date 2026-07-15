from datetime import datetime

from pydantic import BaseModel, Field


class CreateProductRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Product name")
    description: str = Field(default="", max_length=2000, description="Product description")
    price: float = Field(..., gt=0, description="Product price")
    stock: int = Field(default=0, ge=0, description="Available stock")
    category: str = Field(default="", max_length=100, description="Product category")


class UpdateProductRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    price: float | None = Field(None, gt=0)
    stock: int | None = Field(None, ge=0)
    category: str | None = Field(None, max_length=100)
    status: str | None = Field(None, pattern=r"^(active|inactive|archived)$")


class ProductResponse(BaseModel):
    product_id: str
    name: str
    description: str
    price: float
    stock: int
    category: str
    status: str
    version: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None


class ProductFilters(BaseModel):
    category: str | None = None
    status: str | None = None
    min_price: float | None = Field(None, ge=0)
    max_price: float | None = Field(None, ge=0)
    search: str | None = None
