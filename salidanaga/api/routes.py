from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from salidanaga.config import INPUT_DIR, OUTPUT_DIR, WEB_DIR
from salidanaga.processor import AppState, generate_materials_txt, reprocess_latest

router = APIRouter()
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))


def get_state(request: Request) -> AppState:
    return request.app.state.app_state


@router.get("/")
def index(request: Request):
    state = get_state(request)
    with state.lock:
        rows = list(state.latest_rows)
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "rows": rows,
                "source": state.latest_source,
                "output": Path(state.latest_output).name if state.latest_output else "",
                "txt_output": Path(state.latest_txt).name if state.latest_txt else "",
                "missing_bom": state.latest_missing_bom,
                "error": state.last_error,
            },
        )


@router.get("/api/status")
def status(request: Request):
    state = get_state(request)
    with state.lock:
        return {
            "source": state.latest_source,
            "output": state.latest_output,
            "txt_output": state.latest_txt,
            "rows_count": len(state.latest_rows),
            "missing_bom": state.latest_missing_bom,
            "error": state.last_error,
        }


@router.post("/reprocess")
def reprocess(request: Request):
    state = get_state(request)
    result = reprocess_latest(state, INPUT_DIR)
    if result is None:
        raise HTTPException(status_code=404, detail="No hay reportes en input/")
    return RedirectResponse("/", status_code=303)


@router.post("/generate-txt")
def generate_txt(request: Request):
    state = get_state(request)
    if not state.latest_rows:
        raise HTTPException(status_code=400, detail="No hay reporte procesado")
    output, _missing = generate_materials_txt(state)
    if output is None:
        raise HTTPException(status_code=400, detail="No hay materia prima configurada")
    return RedirectResponse("/", status_code=303)


@router.get("/download/xlsx")
def download_xlsx(request: Request):
    state = get_state(request)
    if not state.latest_output:
        raise HTTPException(status_code=404, detail="No hay archivo generado")
    path = Path(state.latest_output)
    return FileResponse(path, filename=path.name)


@router.get("/download/txt")
def download_txt(request: Request):
    state = get_state(request)
    if not state.latest_txt:
        raise HTTPException(status_code=404, detail="No hay TXT generado")
    path = Path(state.latest_txt)
    return FileResponse(path, filename=path.name)


@router.get("/productos")
def productos(request: Request):
    state = get_state(request)
    products = state.db.list_products(active_only=False)
    classifications = state.db.list_classifications()
    class_map = {c.id: c.name for c in classifications}
    product_views = []
    for product in products:
        materials = state.db.list_materials(product.id)
        product_views.append(
            {
                "product": product,
                "classification_name": class_map.get(product.classification_id, "Sin clasificar"),
                "materials_count": len(materials),
            }
        )
    return templates.TemplateResponse(
        request,
        "productos.html",
        {
            "products": product_views,
            "classifications": classifications,
        },
    )


@router.post("/productos/create")
def create_product(
    request: Request,
    clave: str = Form(...),
    description: str = Form(...),
    classification_id: str = Form(""),
    sort_order: int = Form(0),
):
    state = get_state(request)
    class_id = int(classification_id) if classification_id else None
    state.db.create_product(clave.strip(), description.strip(), class_id, sort_order)
    return RedirectResponse("/productos", status_code=303)


@router.post("/productos/{product_id}/update")
def update_product(
    request: Request,
    product_id: int,
    clave: str = Form(...),
    description: str = Form(...),
    classification_id: str = Form(""),
    sort_order: int = Form(0),
    active: str = Form("1"),
):
    state = get_state(request)
    class_id = int(classification_id) if classification_id else None
    state.db.update_product(
        product_id,
        clave.strip(),
        description.strip(),
        class_id,
        sort_order,
        active == "1",
    )
    return RedirectResponse(f"/productos/{product_id}", status_code=303)


@router.post("/productos/{product_id}/delete")
def delete_product(request: Request, product_id: int):
    state = get_state(request)
    state.db.delete_product(product_id)
    return RedirectResponse("/productos", status_code=303)


@router.get("/productos/{product_id}")
def product_detail(request: Request, product_id: int):
    state = get_state(request)
    product = state.db.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    materials = state.db.list_materials(product_id)
    classifications = state.db.list_classifications()
    return templates.TemplateResponse(
        request,
        "producto_detail.html",
        {
            "product": product,
            "materials": materials,
            "classifications": classifications,
        },
    )


@router.post("/productos/{product_id}/materials/add")
def add_material(
    request: Request,
    product_id: int,
    material_clave: str = Form(...),
    material_name: str = Form(...),
    qty_per_unit: float = Form(1),
):
    state = get_state(request)
    state.db.add_material(product_id, material_clave.strip(), material_name.strip(), qty_per_unit)
    return RedirectResponse(f"/productos/{product_id}", status_code=303)


@router.post("/materials/{material_id}/update")
def update_material(
    request: Request,
    material_id: int,
    product_id: int = Form(...),
    material_clave: str = Form(...),
    material_name: str = Form(...),
    qty_per_unit: float = Form(1),
):
    state = get_state(request)
    state.db.update_material(material_id, material_clave.strip(), material_name.strip(), qty_per_unit)
    return RedirectResponse(f"/productos/{product_id}", status_code=303)


@router.post("/materials/{material_id}/delete")
def delete_material(request: Request, material_id: int, product_id: int = Form(...)):
    state = get_state(request)
    state.db.delete_material(material_id)
    return RedirectResponse(f"/productos/{product_id}", status_code=303)


@router.get("/clasificaciones")
def clasificaciones(request: Request):
    state = get_state(request)
    items = state.db.list_classifications()
    return templates.TemplateResponse(
        request,
        "clasificaciones.html",
        {"classifications": items},
    )


@router.post("/clasificaciones/create")
def create_classification(
    request: Request,
    name: str = Form(...),
    sort_order: int = Form(0),
):
    state = get_state(request)
    state.db.create_classification(name.strip(), sort_order)
    return RedirectResponse("/clasificaciones", status_code=303)


@router.post("/clasificaciones/{class_id}/update")
def update_classification(
    request: Request,
    class_id: int,
    name: str = Form(...),
    sort_order: int = Form(0),
):
    state = get_state(request)
    state.db.update_classification(class_id, name.strip(), sort_order)
    return RedirectResponse("/clasificaciones", status_code=303)


@router.post("/clasificaciones/{class_id}/delete")
def delete_classification(request: Request, class_id: int):
    state = get_state(request)
    state.db.delete_classification(class_id)
    return RedirectResponse("/clasificaciones", status_code=303)


@router.get("/exclusiones")
def exclusiones(request: Request):
    state = get_state(request)
    items = state.db.list_exclusions()
    return templates.TemplateResponse(
        request,
        "exclusiones.html",
        {"exclusions": items},
    )


@router.post("/exclusiones/create")
def create_exclusion(request: Request, clave: str = Form(...), reason: str = Form("")):
    state = get_state(request)
    state.db.add_exclusion(clave.strip().upper(), reason.strip())
    return RedirectResponse("/exclusiones", status_code=303)


@router.post("/exclusiones/{clave}/delete")
def delete_exclusion(request: Request, clave: str):
    state = get_state(request)
    state.db.remove_exclusion(clave)
    return RedirectResponse("/exclusiones", status_code=303)
