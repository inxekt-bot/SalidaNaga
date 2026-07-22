CREATE TABLE IF NOT EXISTS classifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    color TEXT NOT NULL DEFAULT '#FFF3B0'
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    clave TEXT NOT NULL,
    description TEXT NOT NULL,
    classification_id INTEGER REFERENCES classifications(id),
    sort_order INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    missing_qty_default INTEGER,
    UNIQUE(clave, description)
);

CREATE TABLE IF NOT EXISTS excluded_products (
    clave TEXT PRIMARY KEY,
    reason TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS product_materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    material_clave TEXT NOT NULL,
    material_name TEXT NOT NULL,
    qty_per_unit REAL NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS processed_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT NOT NULL,
    processed_at TEXT NOT NULL,
    output_file TEXT
);

CREATE TABLE IF NOT EXISTS report_quantities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL REFERENCES processed_reports(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES products(id),
    clave TEXT NOT NULL,
    description TEXT NOT NULL,
    quantity INTEGER
);

CREATE INDEX IF NOT EXISTS idx_products_classification ON products(classification_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_products_clave ON products(clave);
CREATE INDEX IF NOT EXISTS idx_materials_product ON product_materials(product_id);
