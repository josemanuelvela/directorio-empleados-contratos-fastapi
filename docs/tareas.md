# Tareas de implementación

Derivadas de `docs/spec.md` (v3). Se implementan **en este orden**: cada tarea solo depende de las
anteriores. «Hecho cuando» incluye siempre que los tests de las tareas anteriores sigan en verde.

Notas comunes a todas las tareas:

- Los endpoints se declaran con `def` (no `async def`): leen y escriben ficheros de forma bloqueante
  y, desde T-11, usan el `threading.Lock` `storage.CERROJO`.
- El código llama a `storage.RUTA_DATOS`, `storage.hoy()`, `storage.CERROJO`, `os.replace` y
  `time.sleep` a través de sus módulos (sección 7 de la spec); nunca con `from ... import` de esos
  nombres. El cerrojo se toma siempre con `with storage.CERROJO:`.
- Para que deshacer un cambio (T-12) sea sencillo, `PUT` y `DELETE` **sustituyen** el empleado en la
  lista por una copia nueva (`model_copy(update=...)`) en lugar de modificarlo en el sitio.

---

## T-01. Enums y modelos Pydantic

- **Qué:** crear los enums `Cargo` y `TipoContrato` (`StrEnum`, con `TipoContrato.PRACTICAS = "prácticas"`)
  y los modelos `EmpleadoCrear`, `EmpleadoActualizar`, `Empleado`, `ContratoCrear` y `Contrato` con
  los campos, valores por defecto y validaciones de las secciones 3 y 4 de la spec: `nombre`
  recortado y de 1 a 100 caracteres, `EmailStr`, `salario_anual` finito y mayor que 0, y las reglas
  de `fecha_fin` con los mensajes exactos M-422-1 y M-422-2.
- **Ficheros:** `app/models.py` (nuevo).
- **Criterios:** ninguno por sí sola; prepara los CA de validación (CA-05 a CA-08, CA-28, CA-33 a
  CA-38), que se comprueban con T-03, T-07 y T-08.
- **Hecho cuando:** `from app.models import Cargo, TipoContrato, EmpleadoCrear, EmpleadoActualizar, Empleado, ContratoCrear, Contrato`
  funciona, y `mypy app` y `ruff check app` no dan errores.

## T-02. Almacenamiento y lifespan

- **Qué:** implementar en `app/storage.py` los almacenes `empleados: list[Empleado]` y
  `contratos: list[Contrato]`; `cargar()`, que los vacía y rellena **en el sitio** desde
  `RUTA_DATOS` validando cada elemento con su modelo de salida y cada contrato con las reglas de
  `fecha_fin` de RN-10, las mismas que aplica `ContratoCrear` en T-01 (mejor reutilizar esa
  validación que duplicarla). Fichero inexistente → almacenes vacíos. Fichero corrupto según RN-14
  → `RuntimeError` con `corrupto` y la ruta, sin tocar el fichero; incluye los contratos
  `temporal` o `prácticas` sin `fecha_fin` (clave ausente o `null`) o con `fecha_fin` anterior a
  `fecha_inicio` (N-18), y los invariantes: ids de empleado, `id_contrato` o emails repetidos, y
  contratos de un empleado que no existe. `guardar()` escribe
  `{"empleados": [...], "contratos": [...]}` con `model_dump(mode="json")`, `ensure_ascii=False` e
  `indent=2` en UTF-8, en un temporal de la misma carpeta (creándola si falta) que sustituye al
  definitivo con `os.replace`. Ni `cargar()` ni `guardar()` toman el cerrojo (RN-18, N-17). Registrar en
  `app/main.py` un lifespan que llama a `cargar()` antes del `yield` (y nada después). `hoy()` y
  `CERROJO` ya existen: no se tocan.
- **Ficheros:** `app/storage.py`, `app/main.py` y, si la comprobación de `fecha_fin` reutiliza la
  validación de T-01, `app/models.py`.
- **Criterios:** CA-57, CA-62.
- **Hecho cuando:** pasan los tests de CA-57 y CA-62, y `mypy app` y `ruff check app` no dan
  errores.

## T-03. Alta y listado básico de empleados

- **Qué:** crear el router de `/empleados` con `POST /empleados` (201; `id` = máximo + 1;
  `activo = true`; 409 M-409-EMAIL si el email ya lo usa otro empleado, sin distinguir mayúsculas;
  `guardar()` tras el alta) y `GET /empleados` sin filtros (todos, ordenados por `id`), y
  registrarlo en `app/main.py`.
- **Ficheros:** `app/routers/empleados.py` (nuevo), `app/main.py`.
- **Criterios:** CA-01, CA-02, CA-03, CA-04, CA-05, CA-06, CA-07, CA-08, CA-09, CA-10.
- **Hecho cuando:** pasan los tests de CA-01 a CA-10.

## T-04. Detalle de empleado

- **Qué:** añadir `GET /empleados/{id}` (200 con el empleado; 404 M-404 si no existe).
- **Ficheros:** `app/routers/empleados.py`.
- **Criterios:** CA-11, CA-12, CA-13.
- **Hecho cuando:** pasan los tests de CA-11 a CA-13.

## T-05. Baja lógica

- **Qué:** añadir `DELETE /empleados/{id}` (pone `activo = false`, idempotente, 200 con el
  empleado; 404 M-404; `guardar()` siempre que el empleado exista).
- **Ficheros:** `app/routers/empleados.py`.
- **Criterios:** CA-14, CA-15, CA-16, CA-17.
- **Hecho cuando:** pasan los tests de CA-14 a CA-17.

## T-06. Filtros del listado de empleados

- **Qué:** añadir a `GET /empleados` los query params opcionales `cargo` (`Cargo`) y `activo`
  (booleano), combinados con Y.
- **Ficheros:** `app/routers/empleados.py`.
- **Criterios:** CA-18, CA-19, CA-20, CA-21.
- **Hecho cuando:** pasan los tests de CA-18 a CA-21.

## T-07. Actualización de empleado

- **Qué:** añadir `PUT /empleados/{id}` con `EmpleadoActualizar`: sustituye `nombre`, `email` y
  `cargo`; aplica `activo` solo si no es `null`; nunca cambia el `id`; 404 M-404; 409 M-409-EMAIL
  si el email lo usa **otro** empleado; `guardar()` tras el cambio.
- **Ficheros:** `app/routers/empleados.py`.
- **Criterios:** CA-22, CA-23, CA-24, CA-25, CA-26, CA-27, CA-28, CA-29.
- **Hecho cuando:** pasan los tests de CA-22 a CA-29.

## T-08. Alta de contratos

- **Qué:** crear el router de contratos con `POST /empleados/{id}/contratos` (201;
  `id_contrato` = máximo global + 1; `id_empleado` tomado de la ruta; 404 M-404 si el empleado no
  existe; 409 M-409-BAJA si está dado de baja; `guardar()` tras el alta) y registrarlo en
  `app/main.py`.
- **Ficheros:** `app/routers/contratos.py` (nuevo), `app/main.py`.
- **Criterios:** CA-30, CA-31, CA-32, CA-33, CA-34, CA-35, CA-36, CA-37, CA-38, CA-39, CA-40,
  CA-41, CA-42.
- **Hecho cuando:** pasan los tests de CA-30 a CA-42.

## T-09. Listado de contratos con filtro `vencidos`

- **Qué:** añadir `GET /empleados/{id}/contratos` (200 con los contratos del empleado ordenados por
  `id_contrato`, también si está dado de baja; 404 M-404) con el query param opcional `vencidos`
  (booleano), calculando «vencido» con `storage.hoy()` según RN-11.
- **Ficheros:** `app/routers/contratos.py`.
- **Criterios:** CA-43, CA-44, CA-45, CA-46, CA-47, CA-48, CA-49, CA-50, CA-51, CA-52 (CA-51 y
  CA-52 comprueban de extremo a extremo la persistencia de T-02).
- **Hecho cuando:** pasan los tests de CA-43 a CA-52.

## T-10. Robustez de la entrada

- **Qué:** registrar en `app/main.py` un manejador propio de `RequestValidationError` que devuelve
  422 con el formato habitual de FastAPI, saneando recursivamente los errores según RN-19 (`float`
  no finitos a texto; cadenas no codificables en UTF-8, también claves y `msg`, con
  `backslashreplace`; valores `bytes` decodificados como UTF-8 con `backslashreplace`), y asegurar
  en `app/models.py` que `nombre` y `email` rechazan con 422 las cadenas no codificables en UTF-8
  (RN-20). El 400 M-400 de un cuerpo `application/json` no UTF-8 lo da FastAPI por defecto: no se
  programa, solo se comprueba (CA-65).
- **Ficheros:** `app/main.py`, `app/models.py`.
- **Criterios:** CA-53, CA-54, CA-55, CA-56, CA-64, CA-65.
- **Hecho cuando:** pasan los tests de CA-53 a CA-56, CA-64 y CA-65.

## T-11. Exclusión mutua en escrituras y lecturas

- **Qué:** con el cerrojo `storage.CERROJO` que ya define el esqueleto, ejecutar dentro de
  `with storage.CERROJO:` cada operación de escritura completa de los cuatro endpoints que escriben
  (las comprobaciones que dependen del estado —existencia, empleado activo, email libre, siguiente
  id—, el cambio en memoria y `guardar()`) y todo lo que consultan los tres `GET` (existencia,
  filtros y orden), que construyen su respuesta con copias de los modelos hechas dentro del cerrojo
  (RN-18). El cerrojo se toma una sola vez por petición.
- **Ficheros:** `app/routers/empleados.py`, `app/routers/contratos.py`.
- **Criterios:** CA-58. Prepara CA-63, que necesita la vuelta atrás de T-12 y se comprueba allí.
- **Hecho cuando:** pasa el test de CA-58 y los siete endpoints usan `with storage.CERROJO:`.

## T-12. Reintentos del guardado y vuelta atrás

- **Qué:** en `guardar()`, reintentar `os.replace` ante `PermissionError` hasta 5 intentos en total
  con pausas `time.sleep` de 0,05, 0,1, 0,2 y 0,4 s; ante cualquier fallo (agotados los intentos u
  otro `OSError`, que no se reintenta), borrar el temporal y propagar la excepción. En los cuatro
  endpoints que escriben, si `guardar()` falla, deshacer el cambio en memoria dentro del cerrojo y
  responder 500 M-500 de forma controlada (`HTTPException`), según RN-16 y RN-17. Con T-11, un
  `GET` simultáneo espera al cerrojo y no ve el cambio deshecho (RN-18).
- **Ficheros:** `app/storage.py`, `app/routers/empleados.py`, `app/routers/contratos.py`.
- **Criterios:** CA-59, CA-60, CA-61, CA-63.
- **Hecho cuando:** pasan los tests de CA-59 a CA-61 y CA-63.

## T-13. Cierre: suite completa y calidad

- **Qué:** ejecutar la suite completa, `mypy` y Ruff sobre `app/` y corregir lo que indiquen, sin
  `# type: ignore` ni `# noqa`.
- **Ficheros:** los de `app/` que haga falta corregir.
- **Criterios:** CA-01 a CA-65 (todos).
- **Hecho cuando:** 100 % de los tests en verde, y `mypy app`, `ruff check .` y
  `ruff format --check .` sin errores; `git status` muestra que los tests no han creado
  `app/db/empleados.json`.
