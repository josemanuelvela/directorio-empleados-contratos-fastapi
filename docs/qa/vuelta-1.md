# Informe QA — Directorio de empleados y contratos (vuelta 1)

**Veredicto global:** KO

**Resumen:** 65 CA verificados (63 OK, 2 con hallazgos) · 1 KO · 8 WARNING

El KO es menor: una anotación de retorno que falta en un fichero de tests. Todas las herramientas pasan, todos los CA tienen test y la rúbrica está cubierta. El código de `app/` cumple la spec v4.

## 1. Herramientas ejecutadas
| Herramienta | Comando | Resultado |
|---|---|---|
| Python | `uv run --no-sync python --version` | 3.13.18 (OK; `.venv` existe) |
| pytest | `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` | 170 passed (dos ejecuciones completas) |
| pytest, tests con hilos | los mismos filtros (CA-58, CA-59 a CA-61, CA-63) | 8 passed en cada una de 6 ejecuciones seguidas, sin flakiness |
| mypy | `... -m mypy --cache-dir=/dev/null app` | Success: no issues found in 7 source files |
| Ruff lint | `ruff check --no-fix --no-cache .` | All checks passed |
| Ruff formato | `ruff format --check --diff --no-cache .` | 25 files already formatted |
| git | `git status --short` tras ejecutar los tests | Limpio. `app/db/` no existe, así que los tests no escribieron el fichero real. |

Además de los comandos de la lista cerrada usé las herramientas Grep y Glob (solo lectura) para buscar patrones prohibidos.

## 2. Rúbrica
| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03 a 09, 11, 17, 28, 29 | `tests/test_empleados.py` | OK |
| 2. Modelo Contrato y relación con empleado | CA-30 a CA-41, CA-43 | `tests/test_contratos.py` | OK |
| 3. CRUD de empleados | CA-01 a CA-29 | `tests/test_empleados.py` | OK |
| 4. Endpoints de contratos y `vencidos` | CA-30, 40 a 50 | `tests/test_contratos.py` | OK |
| 5. Pruebas con pytest y TestClient (4 obligatorias) | CA-01, CA-05, CA-19, CA-30 | Las cuatro existen con el nombre exacto y pasan (ver abajo) | OK |

Las 4 pruebas obligatorias:
- `test_alta_empleado_correcta` (`tests/test_empleados.py:27`) comprueba 201, el JSON exacto y el fichero.
- `test_alta_empleado_rechazada` (`tests/test_empleados.py:79`) está parametrizada con 4 emails inválidos y 4 cargos inválidos. Comprueba 422, `GET /empleados == []` y que el fichero no existe.
- `test_listado_filtra_por_cargo_y_activo` (`tests/test_empleados.py:247`) cubre los 4 casos de CA-19 con ids exactos.
- `test_registrar_contrato_empleado_existente` (`tests/test_contratos.py:42`) comprueba 201, el cuerpo exacto y el fichero.

## 3. Spec ↔ código ↔ tests
Cada CA está verificado de forma no trivial. Los tests comprueban cuerpo exacto, mensaje exacto, contenido del fichero o ids concretos, y no solo el código HTTP. Resumen por bloques:

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-01 a 10 | Alta, ids, `id` y `activo` ignorados, validaciones 422, 409, arranque sin carpeta | `routers/empleados.py:44`, `models.py:48-77` | `test_empleados.py:27-137` | OK | — | CA-06 compara el conjunto exacto de `loc` con `missing`. |
| CA-11 a 17 | Detalle, 404 con 0 y -1, 422 con id no entero, baja idempotente, email de baja ocupado | `empleados.py:76-113` | `test_empleados.py:140-200` | OK | — | |
| CA-18 a 21 | Filtros `cargo` y `activo` combinados con Y, 422 | `empleados.py:63-73` | `test_empleados.py:221-275` | OK | — | |
| CA-22 a 29 | `PUT`: sustitución, `activo` null, `id` ignorado, 404, 422 sin cambios, 409 | `empleados.py:87-103` | `test_empleados.py:278-413` | OK | — | |
| CA-30 a 42 | Alta de contrato, contador global, `fecha_fin`, 404, 409 de baja, formato del fichero | `routers/contratos.py:14-42`, `models.py:80-93` | `test_contratos.py:42-229` | OK | — | Mensajes M-422-1 y M-422-2 idénticos a la spec (`models.py:90-92`). |
| CA-43 a 52 | Listado, `vencidos` con frontera de `hoy()`, persistencia tras reinicio, ids tras cargar | `contratos.py:45-62`, `storage.py` | `test_contratos.py:239-380` | OK | — | |
| CA-53 a 56 | Valores no finitos, sustitutos Unicode, campos desconocidos | `main.py:34-52`, `models.py:34-48` | `tests/test_robustez.py` | OK | — | |
| CA-57, CA-62 | Fichero corrupto: 6 contenidos de CA-57, 8 casos de CA-62 y 2 casos válidos | `storage.py:32-86` | `test_almacenamiento.py:84-158` | OK | tester (aviso WARNING-5) | Los bytes del fichero no cambian. |
| CA-58 | Concurrencia (a), (b) y (c) | `with storage.CERROJO` en los 4 endpoints de escritura | `test_almacenamiento.py:164-189` | OK | — | Estable en 6 ejecuciones. |
| CA-59 a 61 | Reintentos 0,05 y 0,1; 5 intentos con 4 pausas; otro `OSError` sin reintento; rollback; M-500 | `storage.py:89-111`, `empleados.py:35-41`, `contratos.py:34-40` | `test_almacenamiento.py:215-296` | OK | — | CA-60 cubre (a) a (d) y comprueba bytes del fichero, carpeta y estado. |
| CA-63 | Las lecturas esperan al cerrojo y no ven el cambio deshecho | `with storage.CERROJO` en los 3 `GET` | `test_almacenamiento.py:300-393` | OK | — | Usa el espía exacto de la spec. |
| CA-64, CA-65 | Cuerpo no UTF-8: 422 con `input == "\\xc3("` y 400 M-400 | `main.py:47-52` | `test_robustez.py:216-240` | OK | — | |
| Tareas T-01 a T-13 | Todas implementadas | `app/` | — | OK | — | `git status` limpio y sin `app/db/`. |

Revisión de RN-18 en el código, que no se puede comprobar por HTTP:
- Los 7 endpoints usan `with storage.CERROJO:`, una sola vez por petición.
- Los tres `GET` construyen la respuesta con `model_copy()` dentro del cerrojo: `empleados.py:67`, `empleados.py:78`, `contratos.py:55`.
- Las escrituras devuelven `nuevo.model_copy()` dentro del cerrojo.
- La vuelta atrás se hace dentro del cerrojo: `empleados.py:39` y `empleados.py:63`, y `contratos.py:39`.
- `cargar()` y `guardar()` no toman el cerrojo.
- `os.replace`, `time.sleep`, `storage.hoy()` y `storage.CERROJO` se llaman siempre a través de su módulo.
- `RUTA_DATOS` usa `Path(__file__)`.
- Los temporales se crean en la misma carpeta con `tempfile.mkstemp` y se borran ante cualquier fallo.

Cumplimiento de AGENTS.md en `app/`: tipos completos, `response_model` en los 7 endpoints, `status_code=201` en las 2 altas, mensajes exactos de la spec con `HTTPException`, modelos de entrada y de salida separados, docstring de una línea en cada módulo y función, y Pydantic v2 (`model_validator`, `model_copy`, `model_dump`, `model_validate`). No hay `# type: ignore`, `# noqa`, `except:` sin tipo, `request.json()`, `.dict()` ni `class Config`.

## 4. Reglas del proyecto, calidad técnica y estilo
- **KO** · `tests/test_almacenamiento.py:194` · tester. `FalloDeDisco.__init__` no anota el retorno (`-> None`). AGENTS.md exige anotar parámetros y retorno de todas las funciones. mypy y Ruff no lo detectan, porque mypy solo corre sobre `app/` y la función tiene parámetros anotados. Es trivial de arreglar.
- **WARNING** · `tests/test_almacenamiento.py:57-60, 194-211, 301-313` y las funciones de test · humano. AGENTS.md pide docstring de una línea en cada función pública. Los tests usan un comentario `# CA-xx`, como fija `tester.md`, y los métodos de `FalloDeDisco` y `CerrojoEspia` no tienen docstring. Las dos reglas se contradicen en la práctica. Decidir si se exige docstring en los tests.
- **WARNING** · `tests/ayudas.py`, `tests/test_almacenamiento.py` y `tests/test_robustez.py` · humano. AGENTS.md (tabla «Carpetas») lista `conftest.py`, `test_empleados.py` y `test_contratos.py`. Hay tres ficheros más. No contradicen la spec, pero la tabla está desactualizada.
- **WARNING** · `app/main.py:20` · arquitecto. `storage.cargar()` hace E/S bloqueante dentro de `async def lifespan`. Es lo que pide la spec (lifespan), y es solo al arrancar. La spec o AGENTS.md podrían matizar la regla de no bloquear en `async def`.
- **WARNING** · `tests/test_almacenamiento.py:84-115` (CA-57 y CA-62) · tester. Ningún test comprueba que el mensaje del `RuntimeError` contiene la **ruta** del fichero. RN-14 y T-02 lo exigen, y el CA solo exige `corrupto`. El código lo cumple (`storage.py:28`), pero no hay test que lo proteja.
- **WARNING** · `tests/test_robustez.py:148-151` · tester. En `test_valores_no_finitos_dan_422_serializable` hay un `if texto == empleado_json(nombre="NaN")` dentro del test parametrizado. Es frágil y poco legible, y conviene un test aparte o un parámetro. Los demás casos solo comprueban 422 serializable y estado intacto, que es lo que pide el CA.
- **WARNING** · `docs/tareas.md:3` · arquitecto. Dice «Derivadas de `docs/spec.md` (v3)», pero la spec vigente es v4. Es una referencia desactualizada sin impacto funcional.
- **WARNING** · `app/routers/empleados.py:35-41` y `63` · desarrollador. `guardar()` solo se captura como `OSError`, que es lo que pide RN-17. La vuelta atrás se repite casi igual en `crear_empleado` y `crear_contrato` (la baja y el `PUT` sí comparten el helper). No es un incumplimiento, y se deja como sugerencia opcional.
- **WARNING** · `tests/test_empleados.py:27` y `tests/test_contratos.py:42` · humano. Las 4 pruebas obligatorias son tests parametrizados o de un solo caso. Cumplen el enunciado, aunque algún evaluador podría esperar que no estén fusionadas con otros CA.

Sin hallazgos:
- Nombres de identificadores en español, sin tildes ni ñ. Las excepciones son términos de framework: `router`, `lifespan`, `app`, `client`.
- Pydantic v2 en todo el código.
- Los tests están aislados: la fixture `client` usa `tmp_path` y `cargar()` vacía los almacenes en cada lifespan.
- Ningún test depende del orden.
- Ningún test escribe en `app/db/empleados.json`. Las sustituciones de `RUTA_DATOS` están en `conftest.py:ruta_datos` y en `test_arranque_sin_fichero_ni_carpeta`.

## 5. Recomendaciones por destino
**Tester (primero, por el KO)**
1. Anotar `-> None` en `FalloDeDisco.__init__` (`tests/test_almacenamiento.py:194`).
2. Añadir, a un test de CA-57 o CA-62, la comprobación de que el mensaje del `RuntimeError` contiene `str(ruta_datos)`.
3. Sacar del test parametrizado de CA-54 el `if texto == ...` (`tests/test_robustez.py:148`).

**Desarrollador**
- Ninguna acción obligatoria. Opcional: unificar la vuelta atrás duplicada entre `crear_empleado` y `crear_contrato`, solo si el humano lo pide.

**Arquitecto**
- Actualizar la referencia «v3» a «v4» en `docs/tareas.md:3`.
- Matizar la regla de bloqueo en `async def` para el `cargar()` del lifespan.

**Humano**
- Decidir si los tests deben llevar docstring, dado que AGENTS.md y `tester.md` se contradicen.
- Actualizar la tabla «Carpetas» de AGENTS.md con `ayudas.py`, `test_almacenamiento.py` y `test_robustez.py`.

Ficheros auditados: `C:\pp\Directorio de empleados y contratos con FastAPI\docs\spec.md`, `docs\tareas.md`, `app\main.py`, `app\models.py`, `app\storage.py`, `app\routers\empleados.py`, `app\routers\contratos.py` y `tests\` (`conftest.py`, `ayudas.py`, `test_empleados.py`, `test_contratos.py`, `test_almacenamiento.py`, `test_robustez.py`).
