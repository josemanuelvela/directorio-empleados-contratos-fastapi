# Directorio de empleados y contratos con FastAPI

Actividad 1 del módulo 2.

## Descripción

API REST que administra el directorio de empleados de una empresa (alta, listado con filtros por
cargo y estado, detalle, actualización y baja lógica) y los contratos laborales de cada empleado
(registro y listado, con filtro de contratos vencidos). Los datos se guardan en
`app/db/empleados.json`: se cargan al arrancar y el fichero se reescribe de forma atómica tras cada
cambio.

## Requisitos

- Python 3.13.
- [uv](https://docs.astral.sh/uv/) (recomendado) o pip.

## Instalación

Con uv, que crea el entorno `.venv` e instala las versiones fijadas en `uv.lock`:

```bash
uv sync
```

Con pip:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    ·    Linux y macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
uv run fastapi dev        # con pip y el entorno activado: fastapi dev
```

La API queda en http://127.0.0.1:8000 y su documentación interactiva (Swagger UI) en
http://127.0.0.1:8000/docs.

La API está pensada para ejecutarse en **un solo proceso**, como con `fastapi dev`: el cerrojo que
protege los datos en memoria y el fichero es del proceso, así que con varios procesos o *workers*
no se garantiza la exclusión mutua entre peticiones.

## Tests y calidad

| Acción | Con uv | Con pip (entorno activado) |
|---|---|---|
| Tests | `uv run python -m pytest -q` | `python -m pytest -q` |
| Tipos (mypy) | `uv run python -m mypy app` | `python -m mypy app` |
| Lint (Ruff) | `uv run ruff check .` | `ruff check .` |
| Formato (Ruff) | `uv run ruff format --check .` | `ruff format --check .` |

Los tests usan un fichero de datos temporal: nunca modifican `app/db/empleados.json`.

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| `POST` | `/empleados` | Da de alta un empleado (201) |
| `GET` | `/empleados` | Lista los empleados; filtros opcionales `cargo` y `activo` |
| `GET` | `/empleados/{id}` | Devuelve un empleado (404 si no existe) |
| `PUT` | `/empleados/{id}` | Actualiza un empleado (`nombre`, `email`, `cargo` y, opcionalmente, `activo`) |
| `DELETE` | `/empleados/{id}` | Baja lógica: pone `activo` a `false` |
| `POST` | `/empleados/{id}/contratos` | Registra un contrato para el empleado (201) |
| `GET` | `/empleados/{id}/contratos` | Lista los contratos del empleado; filtro opcional `vencidos` |

El detalle de cada campo, validación, código de respuesta y mensaje de error está en
`docs/spec.md`.

## Estructura del proyecto

```text
.
├── app/
│   ├── main.py              # crea la app, el lifespan y registra los routers
│   ├── models.py            # modelos Pydantic Empleado y Contrato, y enums de cargo y tipo
│   ├── storage.py           # carga y guardado de app/db/empleados.json
│   ├── routers/
│   │   ├── empleados.py     # endpoints de /empleados
│   │   └── contratos.py     # endpoints de /empleados/{id}/contratos
│   └── db/empleados.json    # datos de la API (se crea al primer guardado; no se versiona)
├── tests/                   # conftest.py, ayudas.py, test_empleados.py, test_contratos.py, test_almacenamiento.py y test_robustez.py
├── docs/
│   ├── enunciado.md         # enunciado, rúbrica y decisiones del humano
│   ├── flujo.md             # flujo de trabajo con agentes y registro de ejecución
│   ├── spec.md              # especificación (fuente de verdad)
│   ├── tareas.md            # tareas de implementación en orden
│   └── qa/                  # informes del QA, uno por vuelta
├── .claude/                 # subagentes (agents/) y permisos (settings.json)
├── .python-version          # versión de Python del entorno (3.13, fijada con uv python pin)
├── AGENTS.md                # reglas comunes de los agentes: stack, carpetas, comandos y orquestación
├── CLAUDE.md                # importa AGENTS.md y añade notas para Claude Code
├── pyproject.toml           # dependencias y configuración de mypy y Ruff
├── uv.lock                  # versiones exactas de las dependencias, para uv sync
├── requirements.txt         # dependencias exportadas con uv export, para instalar con pip
└── README.md                # este fichero
```

## Cómo se ha desarrollado

El proyecto se ha construido con Claude Code siguiendo un flujo dirigido por especificación.
`AGENTS.md` fija las reglas comunes (stack, carpetas, comandos y qué puede tocar cada agente) y
`CLAUDE.md` lo importa. Cuatro subagentes de `.claude/agents/` trabajan en orden: arquitecto (spec,
tareas y esqueleto) → tester (tests en rojo) → desarrollador (código hasta verde) → qa-tester
(auditoría de solo lectura), con revisión humana entre fases; `.claude/settings.json` impone por
permisos parte de las reglas (por ejemplo, ningún agente instala paquetes). Las decisiones y el
registro de ejecución están en `docs/flujo.md`.

## Repositorio

Enlace: https://github.com/josemanuelvela/directorio-empleados-contratos-fastapi
