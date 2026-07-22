from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from salidanaga.config import SAMPLES_DIR
from salidanaga.db.repository import Database
from salidanaga.exporter import export_materials_txt
from salidanaga.parser import parse_expected_report, parse_raw_report
from salidanaga.transformer import rows_to_quantity_map, transform_report


class TransformRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.db")
        self.db.initialize()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_transform_matches_expected_sample(self) -> None:
        antes = SAMPLES_DIR / "AntesReporte22072026-0707.xlsx"
        despues = SAMPLES_DIR / "DespuesReporte22072026-0707.xlsx"
        items = parse_raw_report(antes)
        rows = transform_report(self.db, items)
        expected = parse_expected_report(despues)

        actual_products = [
            {
                "clave": row.clave,
                "description": row.description,
                "quantity": row.quantity,
                "section": row.section,
            }
            for row in rows
            if row.row_type == "product"
        ]
        expected_products = [item for item in expected if item["type"] == "product"]

        self.assertEqual(len(actual_products), len(expected_products))
        for actual, exp in zip(actual_products, expected_products):
            self.assertEqual(actual["clave"], exp["clave"])
            self.assertEqual(actual["description"], exp["description"])
            self.assertEqual(actual["section"], exp["section"])
            self.assertEqual(actual["quantity"], exp["quantity"])

        actual_sections = [row.section for row in rows if row.row_type == "section"]
        expected_sections = [item["section"] for item in expected if item["type"] == "section"]
        self.assertEqual(actual_sections, expected_sections)


class MaterialsExportTest(unittest.TestCase):
    def test_txt_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            from salidanaga import exporter

            original = exporter.OUTPUT_DIR
            exporter.OUTPUT_DIR = Path(tmp)
            try:
                path = export_materials_txt({"PMCE24": 25497, "PMCTO": 25497})
                content = path.read_text(encoding="utf-8")
            finally:
                exporter.OUTPUT_DIR = original
        self.assertIn("PMCE24,25497", content)
        self.assertTrue(content.strip().endswith(",0"))

    def test_bom_aggregation(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        db = Database(Path(tmp.name) / "bom.db")
        db.initialize()
        product = db.get_product(5)  # MCAH
        self.assertIsNotNone(product)
        db.add_material(product.id, "PMCE24", "Envase Orchid", 1)
        db.add_material(product.id, "PMCTO", "Tapa Orange", 1)
        db.add_material(product.id, "BR1045", "Brocha 1045", 1)
        db.add_material(product.id, "XEOAH", "ETIQUETA ANTIHONGOS", 1)

        quantities = {f"{product.clave}|{product.description}": 25497}
        totals, missing = db.aggregate_materials(quantities)
        self.assertEqual(missing, [])
        self.assertEqual(totals["PMCE24"], 25497)
        self.assertEqual(totals["PMCTO"], 25497)
        self.assertEqual(totals["BR1045"], 25497)
        self.assertEqual(totals["XEOAH"], 25497)
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
