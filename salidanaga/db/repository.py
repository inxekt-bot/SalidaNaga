from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from salidanaga.config import DB_PATH, DATA_DIR, UNCategorized_NAME
from salidanaga.db.models import Classification, Product, ProductMaterial, ReportRow
from salidanaga.db.seed import CLASSIFICATIONS, EXCLUDED_PRODUCTS, PRODUCTS


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        schema_path = Path(__file__).with_name("schema.sql")
        with self.connect() as conn:
            conn.executescript(schema_path.read_text(encoding="utf-8"))
            count = conn.execute("SELECT COUNT(*) FROM classifications").fetchone()[0]
            if count == 0:
                self._seed(conn)

    def _seed(self, conn: sqlite3.Connection) -> None:
        for name, sort_order in CLASSIFICATIONS:
            conn.execute(
                "INSERT INTO classifications (name, sort_order) VALUES (?, ?)",
                (name, sort_order),
            )
        for clave, reason in EXCLUDED_PRODUCTS:
            conn.execute(
                "INSERT INTO excluded_products (clave, reason) VALUES (?, ?)",
                (clave, reason),
            )
        class_map = {
            row["name"]: row["id"]
            for row in conn.execute("SELECT id, name FROM classifications")
        }
        for entry in PRODUCTS:
            if len(entry) == 5:
                clave, description, class_name, sort_order, missing_default = entry
            else:
                clave, description, class_name, sort_order = entry
                missing_default = None
            conn.execute(
                """
                INSERT INTO products (clave, description, classification_id, sort_order, missing_qty_default)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clave, description, class_map[class_name], sort_order, missing_default),
            )

    def get_excluded_claves(self) -> set[str]:
        with self.connect() as conn:
            rows = conn.execute("SELECT clave FROM excluded_products").fetchall()
        return {row["clave"] for row in rows}

    def list_classifications(self) -> list[Classification]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, sort_order, color FROM classifications ORDER BY sort_order"
            ).fetchall()
        return [Classification(**dict(row)) for row in rows]

    def create_classification(self, name: str, sort_order: int) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO classifications (name, sort_order) VALUES (?, ?)",
                (name, sort_order),
            )
            return int(cur.lastrowid)

    def update_classification(self, class_id: int, name: str, sort_order: int) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE classifications SET name = ?, sort_order = ? WHERE id = ?",
                (name, sort_order, class_id),
            )

    def delete_classification(self, class_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE products SET classification_id = NULL WHERE classification_id = ?",
                (class_id,),
            )
            conn.execute("DELETE FROM classifications WHERE id = ?", (class_id,))

    def list_products(self, active_only: bool = True) -> list[Product]:
        query = """
            SELECT id, clave, description, classification_id, sort_order, active, missing_qty_default
            FROM products
        """
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY classification_id, sort_order, clave"
        with self.connect() as conn:
            rows = conn.execute(query).fetchall()
        return [
            Product(
                id=row["id"],
                clave=row["clave"],
                description=row["description"],
                classification_id=row["classification_id"],
                sort_order=row["sort_order"],
                active=bool(row["active"]),
                missing_qty_default=row["missing_qty_default"],
            )
            for row in rows
        ]

    def get_product(self, product_id: int) -> Optional[Product]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT id, clave, description, classification_id, sort_order, active, missing_qty_default
                FROM products WHERE id = ?
                """,
                (product_id,),
            ).fetchone()
        if not row:
            return None
        return Product(
            id=row["id"],
            clave=row["clave"],
            description=row["description"],
            classification_id=row["classification_id"],
            sort_order=row["sort_order"],
            active=bool(row["active"]),
            missing_qty_default=row["missing_qty_default"],
        )

    def create_product(
        self, clave: str, description: str, classification_id: Optional[int], sort_order: int
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO products (clave, description, classification_id, sort_order)
                VALUES (?, ?, ?, ?)
                """,
                (clave, description, classification_id, sort_order),
            )
            return int(cur.lastrowid)

    def update_product(
        self,
        product_id: int,
        clave: str,
        description: str,
        classification_id: Optional[int],
        sort_order: int,
        active: bool,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE products
                SET clave = ?, description = ?, classification_id = ?, sort_order = ?, active = ?
                WHERE id = ?
                """,
                (clave, description, classification_id, sort_order, int(active), product_id),
            )

    def delete_product(self, product_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))

    def list_exclusions(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT clave, reason FROM excluded_products ORDER BY clave"
            ).fetchall()
        return [dict(row) for row in rows]

    def add_exclusion(self, clave: str, reason: str = "") -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO excluded_products (clave, reason) VALUES (?, ?)",
                (clave, reason),
            )

    def remove_exclusion(self, clave: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM excluded_products WHERE clave = ?", (clave,))

    def list_materials(self, product_id: int) -> list[ProductMaterial]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, product_id, material_clave, material_name, qty_per_unit
                FROM product_materials WHERE product_id = ? ORDER BY material_clave
                """,
                (product_id,),
            ).fetchall()
        return [ProductMaterial(**dict(row)) for row in rows]

    def add_material(
        self, product_id: int, material_clave: str, material_name: str, qty_per_unit: float
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO product_materials (product_id, material_clave, material_name, qty_per_unit)
                VALUES (?, ?, ?, ?)
                """,
                (product_id, material_clave, material_name, qty_per_unit),
            )
            return int(cur.lastrowid)

    def update_material(
        self, material_id: int, material_clave: str, material_name: str, qty_per_unit: float
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE product_materials
                SET material_clave = ?, material_name = ?, qty_per_unit = ?
                WHERE id = ?
                """,
                (material_clave, material_name, qty_per_unit, material_id),
            )

    def delete_material(self, material_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM product_materials WHERE id = ?", (material_id,))

    def save_report(
        self,
        source_file: str,
        rows: list[ReportRow],
        output_file: str,
    ) -> int:
        processed_at = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO processed_reports (source_file, processed_at, output_file)
                VALUES (?, ?, ?)
                """,
                (source_file, processed_at, output_file),
            )
            report_id = int(cur.lastrowid)
            for row in rows:
                if row.row_type != "product":
                    continue
                product_id = None
                product_row = conn.execute(
                    "SELECT id FROM products WHERE clave = ? AND description = ?",
                    (row.clave, row.description),
                ).fetchone()
                if product_row:
                    product_id = product_row["id"]
                conn.execute(
                    """
                    INSERT INTO report_quantities (report_id, product_id, clave, description, quantity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (report_id, product_id, row.clave, row.description, row.quantity),
                )
            return report_id

    def get_latest_report(self) -> Optional[dict]:
        with self.connect() as conn:
            report = conn.execute(
                """
                SELECT id, source_file, processed_at, output_file
                FROM processed_reports ORDER BY id DESC LIMIT 1
                """
            ).fetchone()
            if not report:
                return None
            quantities = conn.execute(
                """
                SELECT clave, description, quantity
                FROM report_quantities WHERE report_id = ? ORDER BY id
                """,
                (report["id"],),
            ).fetchall()
        return {
            "id": report["id"],
            "source_file": report["source_file"],
            "processed_at": report["processed_at"],
            "output_file": report["output_file"],
            "quantities": {f"{q['clave']}|{q['description']}": q["quantity"] for q in quantities},
        }

    def get_catalog_for_transform(self) -> tuple[list[Classification], list[Product]]:
        classifications = self.list_classifications()
        products = self.list_products(active_only=True)
        return classifications, products

    def aggregate_materials(self, quantities: dict[str, Optional[int]]) -> tuple[dict[str, int], list[str]]:
        totals: dict[str, int] = {}
        missing: list[str] = []
        with self.connect() as conn:
            products = conn.execute(
                """
                SELECT p.id, p.clave, p.description
                FROM products p WHERE p.active = 1
                """
            ).fetchall()
            for product in products:
                key = f"{product['clave']}|{product['description']}"
                qty = quantities.get(key)
                if qty is None or qty <= 0:
                    continue
                materials = conn.execute(
                    """
                    SELECT material_clave, qty_per_unit
                    FROM product_materials WHERE product_id = ?
                    """,
                    (product["id"],),
                ).fetchall()
                if not materials:
                    missing.append(product["clave"])
                    continue
                for material in materials:
                    total = int(qty * material["qty_per_unit"])
                    clave = material["material_clave"]
                    totals[clave] = totals.get(clave, 0) + total
        return totals, missing

    def ensure_uncategorized_classification(self) -> int:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id FROM classifications WHERE name = ?",
                (UNCategorized_NAME,),
            ).fetchone()
            if row:
                return row["id"]
            cur = conn.execute(
                "INSERT INTO classifications (name, sort_order, color) VALUES (?, 999, '#FFD6D6')",
                (UNCategorized_NAME,),
            )
            return int(cur.lastrowid)
