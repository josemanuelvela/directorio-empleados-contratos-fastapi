# Informe QA — Directorio de empleados y contratos (vuelta 2)

**Veredicto global:** OK con warnings

**Resumen:** 65 CA verificados, todos OK · 0 KO · 8 WARNING (los de la vuelta 1 que siguen aplicando, sin ninguno nuevo)

El KO de la vuelta 1 está resuelto y no hay regresiones. La única diferencia respecto a la vuelta 1 es el commit `6303119` «Tester: corrección vuelta 2». Toca solo `tests/test_almacenamiento.py` (+3 −1) y no modifica `app/`, la spec ni las tareas.

## 1. Herramientas ejecutadas
| Herramienta | Comando | Resultado |
|---|---|---|
| Python | `uv run --no-sync python --version` | 3.13.18. El `.venv` existe y `os.name` es `nt`, así que usé `--cache-dir=nul` en mypy. |
| pytest | `uv run --no-sync python -B -m pytest -v -p no:cacheprovider` | 170 passed en 1.78 s. |
| pytest con hilos (CA-58, CA-63) | `tests/test_robustez.py tests/test_almacenamiento.py`, 3 ejecuciones seguidas más la ejecución completa | 57 passed las 3 veces, sin flakiness. |
| mypy | `uv run --no-sync python -B -m mypy --cache-dir=nul app` | Success: no issues found in 7 source files. |
| Ruff lint | `uv run --no-sync ruff check --no-fix --no-cache .` | All checks passed. |
| Ruff formato | `uv run --no-sync ruff format --check --diff --no-cache .` | 26 files already formatted, sin diff. La vuelta 1 contó 25; no sé a qué se debe la diferencia, pero no hay ningún fichero sin formatear. |
| git | `git status --short` tras ejecutar todo | Limpio. `app/db/` no existe, así que los tests no escribieron el fichero real. |
| Búsqueda de patrones prohibidos | `grep` sobre `app` y `tests` | Sin `type: ignore`, `noqa`, `except:` sin tipo, `request.json`, `.dict(`, `class Config` ni `@validator`. |
| Anotaciones con `ast` (propio, en memoria) | Todas las funciones de `app/` y `tests/` | Ninguna sin anotar, parámetros ni retorno. |

## 2. Rúbrica
| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03 a 09, 11, 17, 28, 29 | `tests/test_empleados.py` | OK |
| 2. Modelo Contrato y relación con empleado | CA-30 a CA-41, CA-43 | `tests/test_contratos.py` | OK |
| 3. CRUD de empleados | CA-01 a CA-29 | `tests/test_empleados.py` | OK |
| 4. Endpoints de contratos y `vencidos` | CA-30, 40 a 50 | `tests/test_contratos.py` | OK |
| 5. Pruebas con pytest y TestClient (4 obligatorias) | CA-01, CA-05, CA-19, CA-30 | Las 4 existen con el nombre exacto y pasan | OK |

Las 4 pruebas obligatorias, todas PASSED en la ejecución verbose:
- `test_alta_empleado_correcta`
- `test_alta_empleado_rechazada`, con 8 casos parametrizados
- `test_listado_filtra_por_cargo_y_activo`, con 4 casos
- `test_registrar_contrato_empleado_existente`

## 3. Spec ↔ código ↔ tests
Todos los bloques de CA siguen OK. Las comprobaciones son las de la vuelta 1, sobre un `app/` sin cambios, y los 170 tests pasan.

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-01 a 29 | CRUD de empleados, validaciones, 404, 409, filtros, `PUT`, baja lógica | `app/routers/empleados.py`, `app/models.py` | `tests/test_empleados.py` | OK | — | |
| CA-30 a 52 | Contratos, `vencidos`, persistencia, ids tras cargar | `app/routers/contratos.py`, `app/storage.py` | `tests/test_contratos.py` | OK | — | |
| CA-53 a 56, 64, 65 | Valores no finitos, sustitutos Unicode, cuerpo no UTF-8 | `app/main.py`, `app/models.py` | `tests/test_robustez.py` | OK | — | |
| CA-57 a 63 | Fichero corrupto, concurrencia, reintentos y rollback, lecturas bajo cerrojo | `app/storage.py`, routers | `tests/test_almacenamiento.py` | OK | — | CA-58 y CA-63 estables en 3 ejecuciones. |
| Tareas T-01 a T-13 | Todas implementadas | `app/` | — | OK | — | |

## 4. Reglas del proyecto, calidad técnica y estilo

**KO de la vuelta 1: RESUELTO.**
- `tests/test_almacenamiento.py:194-196`: `FalloDeDisco.__init__` ya lleva `-> None`. La firma está partida en tres líneas por `ruff format`, que da el formato por válido.
- El script `ast` no encuentra ninguna función sin anotar en `app/` ni en `tests/`.

**Sin regresiones:** 170 passed, mypy y Ruff limpios, `git status` limpio, y `app/` y el resto de `tests/` sin cambios.

Sin KO. Los WARNING siguen aplicando y no se elevan; los revisa el humano al final:
- WARNING · `tests/test_almacenamiento.py:57-60, 194-211, 301-313` y las funciones de test · humano. AGENTS.md pide docstring en cada función pública, pero los tests llevan un comentario `# CA-xx`, como fija `tester.md`. Las dos reglas se contradicen. Hay que decidir si los tests llevan docstring.
- WARNING · `tests/ayudas.py`, `tests/test_almacenamiento.py`, `tests/test_robustez.py` · humano. La tabla «Carpetas» de AGENTS.md solo lista `conftest.py`, `test_empleados.py` y `test_contratos.py`. Está desactualizada.
- WARNING · `app/main.py:20` · arquitecto. `storage.cargar()` hace E/S bloqueante dentro de `async def lifespan`. Es lo que pide la spec y solo ocurre al arrancar. Convendría matizar la regla de no bloquear en `async def`.
- WARNING · `tests/test_almacenamiento.py:84-115` (CA-57 y CA-62) · tester. Ningún test comprueba que el mensaje del `RuntimeError` contiene la ruta del fichero, que exigen RN-14 y T-02. El código lo cumple (`storage.py:28`), pero no hay test que lo proteja.
- WARNING · `tests/test_robustez.py:148-151` · tester. Hay un `if texto == empleado_json(nombre="NaN")` dentro del test parametrizado `test_valores_no_finitos_dan_422_serializable`. Es frágil y poco legible.
- WARNING · `docs/tareas.md:3` · arquitecto. Dice «v3», pero la spec vigente es v4. No tiene impacto funcional.
- WARNING · `app/routers/empleados.py:35-41, 63` y `app/routers/contratos.py:34-40` · desarrollador. La vuelta atrás se repite en `crear_empleado` y `crear_contrato`. Es opcional y no incumple nada.
- WARNING · `tests/test_empleados.py:27` y `tests/test_contratos.py:42` · humano. Las pruebas obligatorias están parametrizadas o fusionadas con otros CA. Cumplen el enunciado, aunque algún evaluador podría esperarlas separadas.

Sin hallazgos:
- Identificadores en español, sin tildes ni ñ.
- Pydantic v2 en todo el código.
- Tests aislados, sin dependencia del orden.
- Ningún test escribe en `app/db/empleados.json`.

## 5. Recomendaciones por destino
**Desarrollador:** ninguna acción obligatoria. Opcional: unificar la vuelta atrás duplicada entre `crear_empleado` y `crear_contrato`.

**Tester (opcional, tras la decisión del humano):**
1. Añadir en CA-57 o CA-62 la comprobación de que el mensaje contiene la ruta.
2. Sacar del test parametrizado de CA-54 el `if texto == ...`.

**Arquitecto:**
1. Cambiar «v3» por «v4» en `docs/tareas.md:3`.
2. Matizar la regla de bloqueo en `async def` para el `cargar()` del lifespan.

**Humano:**
1. Decidir si los tests llevan docstring, dado que AGENTS.md y `tester.md` se contradicen.
2. Actualizar la tabla «Carpetas» de AGENTS.md.
3. Decidir si las 4 pruebas obligatorias deben ir aisladas.

Ficheros auditados, todos en `C:\pp\Directorio de empleados y contratos con FastAPI\`: `docs\spec.md`, `docs\tareas.md`, `docs\qa\vuelta-1.md`, `app\main.py`, `app\models.py`, `app\storage.py`, `app\routers\empleados.py`, `app\routers\contratos.py` y `tests\` (`conftest.py`, `ayudas.py`, `test_empleados.py`, `test_contratos.py`, `test_almacenamiento.py`, `test_robustez.py`).
