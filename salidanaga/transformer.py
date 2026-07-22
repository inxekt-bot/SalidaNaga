from __future__ import annotations

from collections import defaultdict
from typing import Optional

from salidanaga.config import UNCategorized_NAME
from salidanaga.db.models import Classification, ParsedReportItem, Product, ReportRow
from salidanaga.db.repository import Database


def _normalize_desc(text: str) -> str:
    return " ".join(text.split())


def _match_quantity(
    product: Product,
    by_clave_desc: dict[str, int],
    by_clave_only: dict[str, list[tuple[str, int]]],
) -> Optional[int]:
    key = f"{product.clave}|{product.description}"
    if key in by_clave_desc:
        return by_clave_desc[key]

    candidates = by_clave_only.get(product.clave, [])
    if not candidates:
        return product.missing_qty_default

    normalized_product = _normalize_desc(product.description).lower()
    for desc, qty in candidates:
        if _normalize_desc(desc).lower() == normalized_product:
            return qty
    return product.missing_qty_default


def build_quantity_maps(items: list[ParsedReportItem]) -> tuple[dict[str, int], dict[str, list[tuple[str, int]]]]:
    by_clave_desc: dict[str, int] = {}
    by_clave_only: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for item in items:
        key = f"{item.clave}|{item.description}"
        by_clave_desc[key] = item.quantity
        by_clave_only[item.clave].append((item.description, item.quantity))
    return by_clave_desc, by_clave_only


def transform_report(db: Database, items: list[ParsedReportItem]) -> list[ReportRow]:
    excluded = db.get_excluded_claves()
    filtered_items = [item for item in items if item.clave not in excluded]

    by_clave_desc, by_clave_only = build_quantity_maps(filtered_items)
    classifications, catalog_products = db.get_catalog_for_transform()

    class_by_id = {c.id: c for c in classifications}
    products_by_class: dict[int, list[Product]] = defaultdict(list)
    unmatched_products: list[Product] = []

    matched_keys: set[str] = set()
    for product in catalog_products:
        qty = _match_quantity(product, by_clave_desc, by_clave_only)
        if qty is not None:
            matched_keys.add(f"{product.clave}|{product.description}")
        if product.classification_id is None:
            unmatched_products.append(product)
        else:
            products_by_class[product.classification_id].append(product)

    extra_rows: list[ReportRow] = []
    for item in filtered_items:
        key = f"{item.clave}|{item.description}"
        if key in matched_keys:
            continue
        extra_rows.append(
            ReportRow(
                row_type="product",
                clave=item.clave,
                description=item.description,
                quantity=item.quantity,
                section=UNCategorized_NAME,
            )
        )

    rows: list[ReportRow] = []
    ordered_classes = sorted(classifications, key=lambda c: c.sort_order)

    for classification in ordered_classes:
        if classification.name == UNCategorized_NAME:
            continue
        section_products = sorted(
            products_by_class.get(classification.id, []),
            key=lambda p: (p.sort_order, p.clave, p.description),
        )
        if not section_products:
            continue

        rows.append(ReportRow(row_type="section", section=classification.name))
        for product in section_products:
            qty = _match_quantity(product, by_clave_desc, by_clave_only)
            rows.append(
                ReportRow(
                    row_type="product",
                    clave=product.clave,
                    description=product.description,
                    quantity=qty,
                    section=classification.name,
                )
            )

    if extra_rows or unmatched_products:
        rows.append(ReportRow(row_type="section", section=UNCategorized_NAME))
        for product in unmatched_products:
            qty = _match_quantity(product, by_clave_desc, by_clave_only)
            rows.append(
                ReportRow(
                    row_type="product",
                    clave=product.clave,
                    description=product.description,
                    quantity=qty,
                    section=UNCategorized_NAME,
                )
            )
        rows.extend(extra_rows)

    return rows


def rows_to_quantity_map(rows: list[ReportRow]) -> dict[str, Optional[int]]:
    return {
        f"{row.clave}|{row.description}": row.quantity
        for row in rows
        if row.row_type == "product"
    }
