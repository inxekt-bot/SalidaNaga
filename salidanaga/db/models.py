from dataclasses import dataclass
from typing import Optional


@dataclass
class Classification:
    id: int
    name: str
    sort_order: int
    color: str


@dataclass
class Product:
    id: int
    clave: str
    description: str
    classification_id: Optional[int]
    sort_order: int
    active: bool
    missing_qty_default: Optional[int] = None


@dataclass
class ProductMaterial:
    id: int
    product_id: int
    material_clave: str
    material_name: str
    qty_per_unit: float


@dataclass
class ReportRow:
    row_type: str  # "section" | "product"
    clave: str = ""
    description: str = ""
    quantity: Optional[int] = None
    section: str = ""


@dataclass
class ParsedReportItem:
    clave: str
    description: str
    quantity: int
    warehouse: str = ""
