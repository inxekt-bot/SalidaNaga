# SalidaNaga

App local para procesar reportes de inventario de Apatzingan, agruparlos por clasificacion y generar un TXT agregado de materia prima (tapas, envases, etiquetas, etc.).

## Problema que resuelve

El sistema de inventarios exporta un reporte crudo (`.xlsx`) con columnas `CLAVE`, `PRODUCTO`, `TOTAL DE PIEZAS`, `ALMACEN` y sufijos `_` en los datos. Hoy ese reporte se edita manualmente en Excel para:

- limpiar datos
- quitar productos no deseados
- agrupar por clasificacion (filas amarillas: Orchid, Cilindrica, Polvo Acrilico, etc.)
- reordenar productos

**SalidaNaga automatiza ese flujo** y ademas permite definir la materia prima (BOM) de cada producto para generar un archivo TXT con las cantidades totales de insumos.

## Requisitos

- Python 3.11+
- Linux/macOS/Windows

## Instalacion

```bash
git clone https://github.com/Inxekto/SalidaNaga.git
cd SalidaNaga
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
python -m salidanaga
```

Abre en el navegador: **http://127.0.0.1:8765**

### Flujo diario

1. Exporta el reporte de inventarios como `.xlsx`
2. Copialo a la carpeta `input/`
3. La app lo detecta y procesa automaticamente
4. Revisa el reporte agrupado en el navegador
5. Configura la materia prima de cada producto (primera vez)
6. Genera el TXT de insumos agregados desde la pantalla principal

## Estructura del proyecto

```
SalidaNaga/
├── input/          # Coloca aqui los reportes .xlsx (vigilados automaticamente)
├── output/         # Reportes procesados y TXT generados
├── data/           # Base de datos SQLite (local, no se sube a git)
├── samples/        # Ejemplos Antes/Despues para referencia
└── salidanaga/     # Codigo de la aplicacion
```

## Pantallas

| Ruta | Funcion |
|---|---|
| `/` | Reporte procesado agrupado por clasificacion |
| `/productos` | Catalogo de productos y BOM de materia prima |
| `/clasificaciones` | Secciones amarillas del reporte |
| `/exclusiones` | Claves que no deben aparecer en el reporte |

## Formato del TXT de materia prima

Ejemplo para el producto `MCAH` con cantidad 25497:

```
PMCE24,25497
PMCTO,25497
BR1045,25497
XEOAH,25497
,0
```

- Una linea por clave de insumo: `clave,cantidad_total`
- Las cantidades se suman entre todos los productos del reporte
- La ultima linea siempre es `,0`

## Configuracion de materia prima (BOM)

1. Ve a **Productos / BOM**
2. Selecciona un producto (ej. `MCAH`)
3. Asigna su clasificacion si aun no la tiene
4. Agrega insumos: clave, nombre y cantidad por unidad

La primera vez que registres un producto, indicale en que clasificacion (seccion amarilla) debe aparecer.

## Exclusiones preconfiguradas

Estas claves se omiten del reporte procesado:

`MCBP`, `MCBS`, `MCE32`, `MCEFS`, `MCLOH`, `MCLS`, `MCLSP`, `MCPN`

Puedes editarlas en `/exclusiones`.

## Pruebas

```bash
python -m unittest tests.test_transform -v
```

Valida que el reporte de ejemplo `samples/AntesReporte22072026-0707.xlsx` produce la misma salida que `samples/DespuesReporte22072026-0707.xlsx`.

## Ejemplos incluidos

- `samples/AntesReporte22072026-0707.xlsx` — export crudo del inventario
- `samples/DespuesReporte22072026-0707.xlsx` — resultado esperado tras edicion manual

## Roadmap

- [ ] Soporte para archivos `.xml` sueltos
- [ ] Multiples almacenes
- [ ] Servicio systemd para arranque automatico al encender la PC
- [ ] Import/export del catalogo de productos

## Licencia

Uso interno MC Nails / Inxekto.
