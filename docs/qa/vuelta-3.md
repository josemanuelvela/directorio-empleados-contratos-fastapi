# Informe QA — Directorio de empleados y contratos (vuelta 3)

**Veredicto global:** OK
**Resumen:** 170 tests en verde, 0 KO y 0 WARNING nuevos. Quedan 5 puntos aceptados por el humano, que no cuento como hallazgos.

Hice una auditoría completa de esta vuelta. Releí el diff de los dos cambios de tests y volví a pasar las herramientas. No releí de nuevo uno por uno los 65 CA ni el código de `app/`. Me apoyo en el informe de la vuelta 2 y en que el código de `app/` no cambió, porque el commit `3544693` solo toca dos ficheros de `tests/`. Los barridos de reglas sobre `app/` y `tests/` sí los repetí.

## 1. Herramientas ejecutadas

| Herramienta | Comando | Resultado |
|---|---|---|
| Entorno | `.venv` presente; `uv run --no-sync python --version`; `os.name` | Python 3.13.18; `nt` |
| pytest | `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` | 170 passed en 1,85 s |
| pytest, hilos (CA-58, CA-63) | `tests/test_almacenamiento.py`, 3 ejecuciones | 28 passed las 3 veces, sin intermitencias |
| mypy | `python -B -m mypy --cache-dir=/dev/null app` | Success: no issues found in 7 source files |
| Ruff lint | `ruff check --no-fix --no-cache .` | All checks passed |
| Ruff formato | `ruff format --check --diff --no-cache .` | 27 files already formatted (cuenta los `docs/qa/*.md`) |
| git | `git status --short` | Limpio. `app/db/` no existe, así que los tests no escriben en el fichero real. |

Dos notas sobre la ejecución:
- Lancé mypy con `--cache-dir=/dev/null` en Git Bash, aunque `os.name` es `nt`. Pasó sin problemas y no dejó rastro en el proyecto.
- Mi primer intento de seleccionar los tests con hilos usando `-k` no seleccionó ninguno (170 deselected). Por eso repetí ejecutando el fichero entero, `tests/test_almacenamiento.py`.

## 2. Rúbrica

| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1 a 4 | Sin cambios desde la vuelta 2 | 170 en verde | OK |
| 5, pruebas obligatorias | `test_alta_empleado_correcta`, `test_alta_empleado_rechazada`, `test_listado_filtra_por_cargo_y_activo`, `test_registrar_contrato_empleado_existente` | Existen con el nombre exacto de `.claude/agents/tester.md:51-60` y pasan (4 de 4). Tres están parametrizadas, lo que el humano ya aceptó. | OK |

## 3. Spec ↔ código ↔ tests

Los 65 CA siguen cubiertos y en verde. Solo cambian los tests de los CA siguientes.

| CA | Cambio | Veredicto | Evidencia |
|---|---|---|---|
| CA-57 y CA-62 (arranque con fichero corrupto) | `tests/test_almacenamiento.py:69-76`: el helper `comprobar_arranque_corrupto` captura `pytest.raises(...) as error` y comprueba `assert str(ruta) in str(error.value)`. Mantiene `match="corrupto"` y la comprobación de que el fichero no se toca. | OK, no debilita el test | Es más estricto que antes. La implementación lo cumple: `app/storage.py:26-28` genera `RuntimeError(f"Fichero de datos corrupto ({RUTA_DATOS}): ...")`. El fixture `ruta_datos` (`tests/conftest.py:14-17`) sustituye `RUTA_DATOS` por un fichero temporal con `monkeypatch`. Por eso la ruta del mensaje coincide con `ruta`. |
| CA-54 (valores no finitos) | `tests/test_robustez.py`: se quita `nombre_nan` del parametrizado y se quita el `if texto == ...`. El test parametrizado sigue comprobando que la respuesta es 422 serializable y que el estado no cambia. El caso pasa a `test_nombre_nan_informa_el_input_como_texto`, con las mismas aserciones: `any(loc == ["body","nombre"] and input == "NaN")`, el 422 serializable y `estado == antes`. | OK, no debilita ningún test | El caso `nombre="NaN"` sigue cubierto con las mismas aserciones, y los demás casos no pierden ninguna. El total sigue en 170: se quitó un caso parametrizado y se añadió un test. El test nuevo pasa. |

## 4. Reglas del proyecto, calidad técnica y estilo

No hay KO ni WARNING nuevos.

- OK: `grep` sobre `app/` y `tests/` no encuentra `# type: ignore`, `# noqa`, `except:` sin tipo, `request.json()`, `.dict()`, `class Config` ni `@validator`.
- OK: la persistencia calcula `RUTA_DATOS` desde el código, los tests usan un fichero temporal y `git status` sale limpio.
- OK: sin regresiones. Pytest, mypy y Ruff pasan y no hay cambios en `app/`.

Aceptados por el humano (no se reportan como hallazgos):
- Tests sin docstring.
- Tabla «Carpetas» de AGENTS.md.
- `cargar()` en el lifespan.
- «v3» en `docs/tareas.md`.
- Vuelta atrás duplicada en los routers.
- Pruebas obligatorias parametrizadas.

No encontré ningún motivo nuevo para reabrirlos.

## 5. Recomendaciones por destino

- **Arquitecto:** nada.
- **Tester:** nada. Las dos correcciones son correctas.
- **Desarrollador:** nada.
- **Humano:** nada pendiente. Solo falta guardar este informe en `docs/qa/vuelta-3.md`, como pide AGENTS.md, y hacer el commit «QA vuelta 3». Un informe nuevo en `docs/qa/` subirá el recuento de ficheros de `ruff format` a 28.

Ficheros relevantes:
- `C:\pp\Directorio de empleados y contratos con FastAPI\tests\test_almacenamiento.py`
- `C:\pp\Directorio de empleados y contratos con FastAPI\tests\test_robustez.py`
- `C:\pp\Directorio de empleados y contratos con FastAPI\app\storage.py`
- `C:\pp\Directorio de empleados y contratos con FastAPI\tests\conftest.py`
