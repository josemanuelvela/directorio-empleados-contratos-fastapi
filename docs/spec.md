# Especificación: directorio de empleados y contratos

Versión 4 (arquitecto v4): aplica las decisiones del humano sobre la duda N-19 de la versión 3 y
sobre la duda N-20, planteada en la propia versión 4 (la versión 3 aplicó las de N-17 y N-18 de la
versión 2, y la versión 2, las de N-01 a N-16 de la versión 1). Fuente: `docs/enunciado.md`, incluidas la rúbrica y las 34 «Decisiones del humano» (aquí,
**D-01** a **D-34**). Esta spec es la fuente de verdad para los tests y el código.

## 1. Objetivo

API REST que mantiene el directorio de empleados de una empresa (alta, listado con filtros, detalle,
actualización y baja lógica) y los contratos laborales de cada empleado (registro y listado, con
filtro de contratos vencidos). Los datos persisten en un único fichero JSON que se carga al arrancar
y se reescribe de forma atómica tras cada cambio. La prioridad es cumplir los cinco criterios de la
rúbrica.

## 2. Stack

El indicado en `AGENTS.md`.

## 3. Modelo de datos

**Entrada y salida van en modelos separados** porque el cliente no decide los campos que asigna el
servidor (`id`, `activo` en el alta, `id_contrato`, `id_empleado`): al no estar en el modelo de
entrada, se ignoran si llegan y no se pueden falsificar.

### 3.1 Empleado

**Entrada del alta: `EmpleadoCrear`** (cuerpo de `POST /empleados`)

| Campo | Tipo | Obligatorio | Por defecto | Reglas de validación (si no se cumplen: 422) |
|---|---|---|---|---|
| `nombre` | texto | Sí | — | Se recortan los espacios en blanco de los extremos; **después** debe tener entre 1 y 100 caracteres. Debe poder codificarse en UTF-8 (sin sustitutos Unicode sueltos). |
| `email` | email (`EmailStr`) | Sí | — | Dirección válida para `EmailStr`; se guarda **normalizada** por `EmailStr` (dominio en minúsculas). Debe poder codificarse en UTF-8. Además es único (RN-04), pero ese conflicto da **409**, no 422. |
| `cargo` | `Cargo` | Sí | — | Uno de los valores exactos de la sección 4. |

Cualquier otro campo del cuerpo, incluidos `id` y `activo`, se ignora (D-13, D-34).

**Entrada de la actualización: `EmpleadoActualizar`** (cuerpo de `PUT /empleados/{id}`)

Los tres campos de `EmpleadoCrear`, obligatorios y con las mismas reglas, más:

| Campo | Tipo | Obligatorio | Por defecto | Reglas de validación |
|---|---|---|---|---|
| `activo` | booleano o `null` | No | `null` | Ausente o `null`: `activo` no cambia. `true` o `false`: se aplica. Otro valor no convertible a booleano: 422. |

Cualquier otro campo, incluido `id`, se ignora: el `PUT` nunca cambia el `id` (D-06).

**Salida: `Empleado`** (respuesta de la API y forma guardada en el fichero)

| Campo | Tipo | Obligatorio | Por defecto | Reglas |
|---|---|---|---|---|
| `id` | entero ≥ 1 | Sí | — | Lo asigna el servidor (RN-01). |
| `nombre` | texto | Sí | — | Ya recortado; 1–100 caracteres. |
| `email` | email | Sí | — | Normalizado por `EmailStr`. |
| `cargo` | `Cargo` | Sí | — | |
| `activo` | booleano | Sí | — (sin valor por defecto, N-20) | `false` = dado de baja. En el alta lo pone el servidor a `true` (RN-02). |

La salida tiene **exactamente** estos cinco campos: el detalle no incluye contratos (D-20).

### 3.2 Contrato

**Entrada: `ContratoCrear`** (cuerpo de `POST /empleados/{id}/contratos`)

| Campo | Tipo | Obligatorio | Por defecto | Reglas de validación (si no se cumplen: 422) |
|---|---|---|---|---|
| `fecha_inicio` | fecha ISO `AAAA-MM-DD` | Sí | — | Fecha válida. Puede ser futura (D-26). |
| `fecha_fin` | fecha ISO o `null` | Según `tipo` | `null` | `indefinido`: opcional; ausente o `null` = sin fecha de fin. `temporal` y `prácticas`: **obligatoria**; ausente o `null` → 422 con el mensaje M-422-1. Si viene informada (cualquier `tipo`), debe cumplir `fecha_fin >= fecha_inicio`; si no → 422 con M-422-2 (D-01). |
| `salario_anual` | número (float) | Sí | — | **Finito** (`NaN`, `Infinity`, `-Infinity` y desbordes como `1e999` → 422) y **mayor que 0** (D-11, D-29). |
| `tipo` | `TipoContrato` | Sí | — | Uno de los valores exactos de la sección 4. |

Cualquier otro campo, incluidos `id_contrato` e `id_empleado`, se ignora: el empleado sale **solo de
la ruta** (D-09, D-13).

**Salida: `Contrato`** (respuesta de la API y forma guardada en el fichero)

| Campo | Tipo | Obligatorio | Por defecto | Reglas |
|---|---|---|---|---|
| `id_contrato` | entero ≥ 1 | Sí | — | Lo asigna el servidor con un contador global (RN-01). |
| `id_empleado` | entero ≥ 1 | Sí | — | El `{id}` de la ruta. |
| `fecha_inicio` | fecha ISO | Sí | — | |
| `fecha_fin` | fecha ISO o `null` | Sí (puede ser `null`) | `null` | `null` = sin fecha de fin. |
| `salario_anual` | número | Sí | — | Finito y > 0. |
| `tipo` | `TipoContrato` | Sí | — | |

La salida tiene **exactamente** estos seis campos (no hay campo `vencido`).

### 3.3 Mensajes de error

| Clave | Código | Mensaje exacto | Dónde |
|---|---|---|---|
| M-404 | 404 | `Empleado no encontrado` | `GET`, `PUT` y `DELETE /empleados/{id}`; `POST` y `GET /empleados/{id}/contratos` (D-19) |
| M-409-EMAIL | 409 | `Ya existe un empleado con ese email` | `POST /empleados`, `PUT /empleados/{id}` |
| M-409-BAJA | 409 | `El empleado está dado de baja` | `POST /empleados/{id}/contratos` (D-04) |
| M-500 | 500 | `No se pudieron guardar los datos` | Los cuatro endpoints que escriben (RN-17) |
| M-422-1 | 422 | `fecha_fin es obligatoria en contratos temporales y de prácticas` | `POST /empleados/{id}/contratos` |
| M-422-2 | 422 | `fecha_fin debe ser igual o posterior a fecha_inicio` | `POST /empleados/{id}/contratos` |
| M-400 | 400 | `There was an error parsing the body` | `POST /empleados`, `PUT /empleados/{id}` y `POST /empleados/{id}/contratos`, con un cuerpo enviado como `application/json` que no es UTF-8 válido. Lo genera FastAPI por defecto; el código no lo escribe (RN-19, N-14) |

- 400, 404, 409 y 500: cuerpo `{"detail": "<mensaje exacto>"}`.
- 422: formato por defecto de FastAPI, `{"detail": [<error>, ...]}`, donde cada error es un objeto
  con al menos `type`, `loc` y `msg` (y normalmente `input` y `ctx`). M-422-1 y M-422-2 aparecen
  **dentro** del `msg` de un error, precedidos por el prefijo que añade Pydantic (`"Value error, "`):
  se comprueba que el `msg` **contiene** el mensaje. Los demás textos de los 422 son los de Pydantic
  (en inglés) y no se fijan.

## 4. Enumerados

Valores exactos fijados por el **enunciado** y confirmados por la decisión **D-14**: en minúsculas
y comparados de forma exacta (distingue mayúsculas y tildes). Cualquier otro valor da **422**.

| Enum (`StrEnum`) | Valores exactos | Ejemplos rechazados |
|---|---|---|
| `Cargo` | `desarrollador`, `analista`, `manager`, `soporte` | `gerente`, `Desarrollador`, `MANAGER`, `""` |
| `TipoContrato` | `indefinido`, `temporal`, `prácticas` (**con tilde**) | `practicas` (sin tilde), `Temporal`, `fijo`, `""` |

Los identificadores del código no llevan tilde (`TipoContrato.PRACTICAS`), pero su **valor** es
`"prácticas"`.

## 5. Endpoints

Son exactamente los 7 del enunciado. En todas las rutas, `{id}` es el `id` entero de un empleado.

| Método | Ruta | Parámetros | Respuesta correcta | Errores |
|---|---|---|---|---|
| `POST` | `/empleados` | body: `EmpleadoCrear` | **201** + `Empleado` (`activo: true`) | 422 validación · 400 M-400 · 409 M-409-EMAIL · 500 M-500 |
| `GET` | `/empleados` | query: `cargo` (`Cargo`, opcional), `activo` (booleano, opcional) | **200** + lista de `Empleado` ordenada por `id` | 422 si `cargo` no está en el enum o `activo` no es booleano |
| `GET` | `/empleados/{id}` | path: `id` (entero) | **200** + `Empleado` | 422 `id` no entero · 404 M-404 |
| `PUT` | `/empleados/{id}` | path: `id`; body: `EmpleadoActualizar` | **200** + `Empleado` actualizado | 422 · 400 M-400 · 404 M-404 · 409 M-409-EMAIL · 500 M-500 |
| `DELETE` | `/empleados/{id}` | path: `id` | **200** + `Empleado` con `activo: false` | 422 · 404 M-404 · 500 M-500 |
| `POST` | `/empleados/{id}/contratos` | path: `id`; body: `ContratoCrear` | **201** + `Contrato` | 422 · 400 M-400 · 404 M-404 · 409 M-409-BAJA · 500 M-500 |
| `GET` | `/empleados/{id}/contratos` | path: `id`; query: `vencidos` (booleano, opcional) | **200** + lista de `Contrato` del empleado ordenada por `id_contrato` | 422 · 404 M-404 |

- Un `{id}` que no es un entero (`/empleados/abc`, `/empleados/1.5`) da **422**; un entero que no
  corresponde a ningún empleado, incluidos `0` y negativos, da **404** con M-404 (D-28).
- Los listados son una **lista JSON directa** (`[...]`), sin envoltorio ni paginación (D-21).
- Los booleanos de query aceptan lo que acepta FastAPI por defecto (`true`/`false`, `1`/`0`…);
  cualquier otro texto da 422.
- Un cuerpo que no es UTF-8 válido da **422** si se envía como `text/plain` o
  `application/octet-stream`, y **400** M-400 si se envía como `application/json` (RN-19).

## 6. Reglas de negocio

- **RN-01. Identificadores.** Los asigna el servidor. El `id` de un empleado nuevo es el mayor `id`
  existente + 1, o 1 si no hay ninguno; el `id_contrato` de un contrato nuevo es el mayor
  `id_contrato` existente (de cualquier empleado: contador global) + 1, o 1 si no hay ninguno. Como
  nada se borra físicamente, los ids no se reutilizan, también tras reiniciar (el siguiente es el
  máximo de los guardados + 1) (D-05). Ver N-09 sobre un alta que se deshace.
- **RN-02. Alta de empleado.** Todo empleado nuevo empieza con `activo = true`; `id` y `activo`
  del cuerpo se ignoran (D-13).
- **RN-03. Nombre.** Se recortan los espacios en blanco de los extremos y después se exige
  1–100 caracteres; un nombre solo de espacios da 422 (D-12, D-25).
- **RN-04. Email único.** No puede haber dos empleados con el mismo email, **tampoco si uno está
  dado de baja**. La comparación no distingue mayúsculas: se comparan los emails normalizados
  pasados a minúsculas. Un alta o un `PUT` con un email que ya usa **otro** empleado da 409
  M-409-EMAIL; un `PUT` que mantiene el email del propio empleado es válido (D-03).
- **RN-05. Normalización del email.** Se guarda y devuelve el email tal como lo normaliza
  `EmailStr` (por ejemplo, `Ana@EMPRESA.com` se guarda como `Ana@empresa.com`) (D-24).
- **RN-06. Baja lógica.** `DELETE /empleados/{id}` pone `activo = false` y devuelve 200 con el
  empleado; repetirlo sobre un empleado ya dado de baja vuelve a dar 200 (idempotente). Nunca se
  borra a nadie del fichero. Dar de baja (por `DELETE` o por `PUT` con `"activo": false`) **no
  modifica sus contratos** (D-07, D-23).
- **RN-07. Actualización.** `PUT` sustituye por completo `nombre`, `email` y `cargo`. `activo`:
  ausente o `null`, no cambia; `true` reactiva; `false` da de baja. Nunca cambia el `id`. Se puede
  hacer `PUT` sobre un empleado dado de baja: sigue de baja salvo que el cuerpo traiga
  `"activo": true` (D-06, D-22).
- **RN-08. Filtros del listado.** `cargo` y `activo` son opcionales; si vienen los dos se combinan
  con **Y**. Sin filtros se listan **todos**, incluidos los dados de baja (D-08).
- **RN-09. Asociación contrato–empleado.** El contrato pertenece al empleado de la ruta
  (`id_empleado = {id}`). Para registrarlo, el empleado debe existir (si no, 404 M-404) y estar
  activo (si no, 409 M-409-BAJA). El listado de contratos funciona también con empleados dados de
  baja y devuelve solo los contratos de ese empleado (D-04, D-09, D-10).
- **RN-10. Fechas del contrato.** Las reglas de `fecha_fin` de la sección 3.2 (D-01). No se
  comprueba el solapamiento entre contratos de un mismo empleado (D-15).
- **RN-11. Vencido.** Un contrato está **vencido** si tiene `fecha_fin` y `fecha_fin < hoy`. Un
  contrato que termina hoy sigue vigente; uno sin `fecha_fin` nunca vence. «Hoy» es lo que devuelve
  `storage.hoy()` en el momento de la petición (por defecto `date.today()`, fecha local del
  servidor). Filtro `vencidos`: sin parámetro, todos los contratos; `true`, solo los vencidos;
  `false`, solo los no vencidos (D-02, D-31).
- **RN-12. Orden.** Los empleados salen por `id` ascendente y los contratos por `id_contrato`
  ascendente, con independencia del orden en el fichero (D-16).
- **RN-13. Precedencia de errores.** FastAPI valida ruta, query y cuerpo antes de ejecutar el
  endpoint, así que **422** va primero; después **404** (empleado inexistente) y después **409**
  (email en uso o empleado de baja). Ejemplo: `POST /empleados/999/contratos` con cuerpo inválido da
  422, y con cuerpo válido, 404.
- **RN-14. Persistencia.** Fichero único `RUTA_DATOS` con la forma
  `{"empleados": [...], "contratos": [...]}`, en UTF-8, cuyos elementos son los modelos de salida
  serializados en modo JSON (fechas ISO, `fecha_fin` sin valor como `null`), sin escapar los
  caracteres no ASCII (`"prácticas"` literal) y con sangría de 2 espacios. Se carga al arrancar
  (lifespan) y se guarda tras **cada** operación de escritura (`POST /empleados`, `PUT`, `DELETE`
  —también si se repite— y `POST` de contratos). Las lecturas nunca escriben. Si el fichero **no
  existe** al arrancar, se empieza con los datos vacíos y el fichero (y su carpeta, si falta) se
  crea al primer guardado. Si existe pero está **corrupto**, la app falla al arrancar con un
  `RuntimeError` cuyo mensaje contiene la palabra `corrupto` y la ruta del fichero (el resto del
  texto es libre), y **no lo modifica** (D-17). El fichero está corrupto si se cumple cualquiera de
  estas condiciones (N-10, N-18):
  1. no se puede decodificar como UTF-8 o no es JSON válido (incluido un fichero vacío);
  2. no es un objeto con las claves `empleados` y `contratos`, ambas listas;
  3. algún elemento no valida con su modelo de salida (`Empleado` o `Contrato`) —por ejemplo, un
     empleado sin la clave `activo`, que no tiene valor por defecto (N-20)—, o algún contrato
     incumple las reglas de `fecha_fin` de RN-10 (D-01), las mismas que se exigen en el alta: es
     `temporal` o `prácticas` y no tiene `fecha_fin` (la clave falta o vale `null`), o tiene
     `fecha_fin` anterior a `fecha_inicio`, sea del `tipo` que sea (N-18). Un contrato cuya
     `fecha_fin` es igual a su `fecha_inicio` es válido;
  4. rompe los invariantes de la API: dos empleados con el mismo `id`; dos contratos con el mismo
     `id_contrato`; dos empleados con el mismo email, comparando los emails normalizados pasados a
     minúsculas como en RN-04 (también si alguno está dado de baja); o un contrato cuyo
     `id_empleado` no es el `id` de ningún empleado del fichero.
- **RN-15. Guardado atómico.** Se escribe el contenido completo en un fichero temporal de la
  **misma carpeta** y se sustituye el definitivo con `os.replace`. Si el guardado falla por
  cualquier motivo, el temporal se borra: nunca queda en la carpeta más que `empleados.json` (D-27).
- **RN-16. Reintentos.** Si `os.replace` lanza `PermissionError`, `guardar()` lo reintenta hasta
  **5 intentos en total**, con una pausa (`time.sleep`) antes de cada reintento de **0,05 s, 0,1 s,
  0,2 s y 0,4 s**, en ese orden (sin pausa tras el último intento). Cualquier otro `OSError` se
  propaga sin reintentar y sin pausa (D-32, N-07, N-08).
- **RN-17. Fallo del guardado.** Si `guardar()` termina en error (agotados los reintentos o por
  otro `OSError`), se **deshace el cambio en memoria** (el estado queda como antes de la petición),
  el fichero queda como estaba y la API responde **500** M-500. Es una respuesta controlada, no
  una excepción sin capturar (D-32, N-06, N-07).
- **RN-18. Exclusión mutua.** Hay un único cerrojo del proceso, `storage.CERROJO`
  (`threading.Lock`), que se toma siempre con `with storage.CERROJO:` y una sola vez por petición
  (no es reentrante).
  - **Escrituras.** Cada operación de escritura completa —las comprobaciones que dependen del
    estado (existencia, empleado activo, email libre, siguiente id), el cambio en memoria, el
    guardado y, si falla, la vuelta atrás— se ejecuta con el cerrojo tomado. Así, ninguna
    combinación de peticiones simultáneas corrompe el fichero, repite ids ni deja pasar dos altas
    con el mismo email (D-27).
  - **Lecturas.** Los tres `GET` también toman el cerrojo durante todo lo que consulta el estado
    (existencia del empleado, filtros y orden) y construyen su respuesta con **copias** de los
    modelos (por ejemplo, con `model_copy()`) hechas con el cerrojo tomado; la serialización de la
    respuesta ocurre después, sobre esas copias. Así, un `GET` simultáneo a una escritura nunca ve
    un cambio que después se deshace (RN-17, D-32, N-11).
  - `cargar()` y `guardar()` no toman el cerrojo (N-17).
  - La exclusión mutua es dentro de un proceso: con varios procesos o *workers* no se garantiza
    (N-12).
  - Se comprueba con CA-58 (escrituras) y CA-63 (lecturas). Que las respuestas se construyan con
    copias no se puede comprobar por HTTP de forma determinista: queda como regla y la revisa el QA
    en el código.
- **RN-19. Respuestas 422 siempre serializables.** El manejador de errores de validación de la
  petición devuelve 422 con el formato habitual (`{"detail": [...]}`, la lista que daría FastAPI),
  pero recorre recursivamente los errores (listas, valores **y claves** de diccionarios, incluidos
  `input`, `msg` y `ctx`) y sustituye: los `float` no finitos por el texto `"NaN"`, `"Infinity"` o
  `"-Infinity"`; cualquier cadena que no se pueda codificar en UTF-8 por su versión con escapes
  (equivalente a `encode("utf-8", "backslashreplace").decode("utf-8")`: el sustituto U+D800 pasa a
  ser el texto de seis caracteres `\ud800`); y los valores `bytes` por su texto decodificado como
  UTF-8 con `backslashreplace` (equivalente a `decode("utf-8", "backslashreplace")`: los bytes
  `b"\xc3\x28"` pasan a ser el texto de cinco caracteres `\xc3(`). Ninguna entrada del cliente
  provoca un 500 (D-30, D-33, N-14).
  - Un cuerpo que no es UTF-8 válido enviado como `text/plain` o `application/octet-stream` no se
    interpreta como JSON: llega a la validación como `bytes` y da **422** gracias a esta regla.
  - El mismo cuerpo enviado como `application/json` da **400** M-400
    (`{"detail": "There was an error parsing the body"}`): es el comportamiento por defecto de
    FastAPI (comprobado con FastAPI 0.165.2) y el código no lo cambia (D-34).
- **RN-20. Texto representable.** `nombre` y `email` deben poder codificarse en UTF-8: un sustituto
  Unicode suelto da 422 y no se guarda nada. En `cargo` y `tipo`, un valor así no está en el enum y
  también da 422 (D-33).
- **RN-21. Campos desconocidos.** Se ignoran aunque contengan `NaN`, infinitos o sustitutos
  sueltos, y nunca se guardan (D-34, N-15).
- **RN-22. Lo no previsto.** Comportamiento por defecto de FastAPI y Pydantic v2 (D-34): por
  ejemplo, fechas en formato ISO y `fecha_fin` sin valor devuelta como `null`.

## 7. Contrato para los tests

- La app se importa como `from app.main import app`, y el almacenamiento como `from app import storage`.
- `app/storage.py` define `RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"`.
  `cargar()` y `guardar()` leen `storage.RUTA_DATOS` **en cada llamada**, así que los tests la
  cambian por un fichero temporal con
  `monkeypatch.setattr(storage, "RUTA_DATOS", tmp_path / "empleados.json")`.
- El fichero tiene la forma `{"empleados": [...], "contratos": [...]}` (RN-14). Para leerlo:
  `json.loads(storage.RUTA_DATOS.read_text(encoding="utf-8"))`.
- Los datos se cargan en el **lifespan** de la app con `cargar()`, que vacía los dos almacenes en
  memoria y los rellena desde el fichero; se guardan con `guardar()` tras cada cambio.
- Los tests usan `with TestClient(app) as client:`; sin `with` no se ejecuta el lifespan. Un
  reinicio se simula con dos bloques `with TestClient(app)` sucesivos y el mismo `RUTA_DATOS`.
- **Fichero corrupto (CA-57, CA-62):** al entrar en `with TestClient(app)` se lanza `RuntimeError`
  con `corrupto` en el mensaje: `pytest.raises(RuntimeError, match="corrupto")`.
- **Fijar «hoy»:** `app/storage.py` define `hoy() -> date` (ya está en el esqueleto). El código lo
  llama siempre como `storage.hoy()` (nunca `from app.storage import hoy`), así que los tests lo
  fijan con `monkeypatch.setattr(storage, "hoy", lambda: date(2030, 6, 15))`.
- **Fallos de disco:** `guardar()` llama a `os.replace` y a `time.sleep` a través de sus módulos
  (`import os`, `import time`). Los tests los sustituyen con `monkeypatch.setattr(os, "replace", ...)`
  y `monkeypatch.setattr(time, "sleep", ...)` (no con `storage.os` ni `storage.time`, que no existen
  en el esqueleto).
- **Cuerpos con `NaN`, infinitos o sustitutos:** se envían como texto JSON literal:
  `client.post(url, content='{"salario_anual": NaN, ...}', headers={"Content-Type": "application/json"})`.
  El sustituto se escribe como el escape JSON `\ud800` (en Python, `"\\ud800"` dentro del texto).
- **Cuerpos que no son UTF-8 (CA-64, CA-65):** se envían como bytes con la cabecera explícita:
  `client.post(url, content=b"\xc3\x28", headers={"Content-Type": "text/plain"})` (o
  `application/octet-stream`, o `application/json`).
- **Concurrencia:** varias peticiones simultáneas con el mismo `client` desde hilos
  (`concurrent.futures.ThreadPoolExecutor`) dentro del bloque `with`.
- **Cerrojo (CA-63):** `app/storage.py` define `CERROJO = threading.Lock()` (ya está en el
  esqueleto). El código lo toma siempre con `with storage.CERROJO:` (nunca
  `from app.storage import CERROJO` ni `acquire()`/`release()` sueltos), así que los tests lo
  sustituyen con `monkeypatch.setattr(storage, "CERROJO", espia)`, donde `espia` solo necesita
  `__enter__` y `__exit__`.
- Los query params booleanos se envían como texto (`params={"activo": "false"}`).
- **Emails de prueba** con el dominio `empresa.com` y en minúsculas (salvo donde un CA pide
  mayúsculas). `EmailStr` rechaza dominios de uso especial como `.test`, `.local` o `localhost`.
- Los tests no acceden a los almacenes en memoria: comprueban por HTTP y leyendo `RUTA_DATOS`. Nunca
  escriben en el `app/db/empleados.json` real.

## 8. Criterios de aceptación

**Datos de ejemplo** (los CA los usan salvo que digan otra cosa):

- `EMPLEADO = {"nombre": "Ana García", "email": "ana@empresa.com", "cargo": "desarrollador"}`
- `CONTRATO = {"fecha_inicio": "2024-01-01", "fecha_fin": "2999-12-31", "salario_anual": 30000.0, "tipo": "temporal"}`

**«No se guarda nada»** significa: lo que devuelve la API y el contenido de `RUTA_DATOS` (o su
inexistencia) son los mismos que antes de la petición. Cada test empieza sin fichero de datos.

### A. Alta y listado básico de empleados

- **CA-01 (alta correcta, rúbrica).** `POST /empleados` con `EMPLEADO` → **201** y el cuerpo es
  exactamente `{"id": 1, "nombre": "Ana García", "email": "ana@empresa.com", "cargo": "desarrollador", "activo": true}`.
  El fichero existe y es `{"empleados": [<ese objeto>], "contratos": []}`.
- **CA-02.** Tres altas con emails distintos → ids `1`, `2` y `3`; `GET /empleados` → **200** y una
  lista con los tres, en el orden de ids `[1, 2, 3]`.
- **CA-03.** `POST /empleados` con `EMPLEADO` más `"id": 99` y `"activo": false` → **201** con
  `id` 1 y `activo` `true`; en el fichero, el empleado tiene `id` 1 y `activo` `true`.
- **CA-04.** Para cada cargo `desarrollador`, `analista`, `manager` y `soporte`: alta → **201** y
  `cargo` igual al enviado.
- **CA-05 (validación rechazada, rúbrica).** `POST /empleados` con `EMPLEADO` cambiando `email` por
  `no-es-un-email`, `ana@`, `@empresa.com` o `ana@empresa`, o cambiando `cargo` por `gerente`,
  `Desarrollador`, `MANAGER` o `""` → **422**, y no se guarda nada: `GET /empleados` → `[]` y el
  fichero no existe.
- **CA-06.** `POST /empleados` sin `nombre`, sin `email`, sin `cargo` o con `{}` → **422**; `detail`
  contiene un error de tipo `missing` con `loc` `["body", "<campo que falta>"]` por cada campo que
  falta. No se guarda nada.
- **CA-07.** `POST /empleados` con `nombre` igual a `""`, `"   "`, 101 letras `a`, o `123` (número)
  → **422**. No se guarda nada.
- **CA-08.** `nombre` `"  Ana  "` → **201** con `nombre` `"Ana"`; 100 letras `a` → **201**;
  `"  "` + 100 letras `a` + `"  "` → **201** con `nombre` de 100 letras `a`.
- **CA-09.** Con `EMPLEADO` dado de alta, un alta con `{"nombre": "Otra Ana", "email": "ana@empresa.com", "cargo": "analista"}`
  → **409** `{"detail": "Ya existe un empleado con ese email"}`; lo mismo con email
  `ANA@empresa.com`. `GET /empleados` sigue devolviendo un solo empleado.
- **CA-10.** Con `RUTA_DATOS` apuntando a `<tmp>/db/empleados.json` (ni el fichero ni la carpeta
  existen): al arrancar, `GET /empleados` → **200** `[]` y el fichero sigue sin existir; tras un
  `POST /empleados` válido, la carpeta y el fichero existen y contienen el empleado.

### B. Detalle de empleado

- **CA-11.** Tras el alta de `EMPLEADO`, `GET /empleados/1` → **200** con exactamente los cinco
  campos de CA-01 (no hay clave `contratos`).
- **CA-12.** `GET /empleados/999`, `GET /empleados/0` y `GET /empleados/-1` → **404**
  `{"detail": "Empleado no encontrado"}`.
- **CA-13.** `GET /empleados/abc` y `GET /empleados/1.5` → **422**.

### C. Baja lógica

- **CA-14.** Tras el alta, `DELETE /empleados/1` → **200** con el empleado y `activo` `false` (los
  demás campos sin cambios). `GET /empleados/1` devuelve `activo` `false`, el empleado sigue
  apareciendo en `GET /empleados` y en el fichero tiene `activo` `false`.
- **CA-15.** Repetir `DELETE /empleados/1` → **200** de nuevo, con `activo` `false`.
- **CA-16.** `DELETE /empleados/999` → **404** `{"detail": "Empleado no encontrado"}`; no se guarda
  nada.
- **CA-17.** Tras dar de baja al empleado 1 (`ana@empresa.com`), un alta con `ana@empresa.com` →
  **409** `{"detail": "Ya existe un empleado con ese email"}`.

### D. Listado con filtros

Datos de D: 1 `Ana` `desarrollador` (`ana@empresa.com`); 2 `Luis` `analista` (`luis@empresa.com`),
dado de baja con `DELETE`; 3 `Marta` `desarrollador` (`marta@empresa.com`); 4 `Pedro` `analista`
(`pedro@empresa.com`).

- **CA-18.** `GET /empleados` sin filtros → **200** con los ids `[1, 2, 3, 4]`, incluido el 2 con
  `activo` `false`.
- **CA-19 (listado con filtros, rúbrica).** `GET /empleados?cargo=analista` → ids `[2, 4]`;
  `?cargo=desarrollador` → `[1, 3]`; `?activo=false` → `[2]`; `?activo=true` → `[1, 3, 4]`. Todas
  con **200**.
- **CA-20.** `?cargo=analista&activo=true` → `[4]`; `?cargo=analista&activo=false` → `[2]`;
  `?cargo=desarrollador&activo=false` → `[]`; `?cargo=manager` → `[]`. Todas con **200**.
- **CA-21.** `?cargo=gerente`, `?cargo=Analista` y `?activo=quizas` → **422**.

### E. Actualización

- **CA-22.** Tras el alta de `EMPLEADO`, `PUT /empleados/1` con
  `{"nombre": "Ana María García", "email": "ana.garcia@empresa.com", "cargo": "manager"}` → **200**
  `{"id": 1, "nombre": "Ana María García", "email": "ana.garcia@empresa.com", "cargo": "manager", "activo": true}`;
  `GET /empleados/1` y el fichero muestran lo mismo.
- **CA-23.** `PUT /empleados/1` con `{"nombre": "Ana G.", "email": "ana@empresa.com", "cargo": "analista"}`
  (mantiene su email) → **200** con esos datos.
- **CA-24.** `PUT /empleados/1` con `EMPLEADO` + `"activo": false` → **200** con `activo` `false`
  (también en el fichero). Después, `PUT` con `EMPLEADO` + `"activo": true` → **200** con `activo`
  `true`. Un empleado dado de baja con `DELETE` también se reactiva así.
- **CA-25.** Tras `DELETE /empleados/1`, `PUT /empleados/1` con
  `{"nombre": "Ana Nueva", "email": "ana@empresa.com", "cargo": "soporte"}` → **200** con los datos
  nuevos y `activo` `false`. Lo mismo si el cuerpo incluye `"activo": null`.
- **CA-26.** `PUT /empleados/1` con `EMPLEADO` + `"id": 99` → **200** con `id` 1;
  `GET /empleados/99` → **404** y `GET /empleados` devuelve un único empleado con `id` 1.
- **CA-27.** `PUT /empleados/999` con `EMPLEADO` → **404** `{"detail": "Empleado no encontrado"}`.
- **CA-28.** `PUT /empleados/1` sin `nombre`, con `email` `no-es-un-email`, con `cargo` `gerente`,
  con `nombre` `"   "` o con `"activo": "quizas"` → **422**; `GET /empleados/1` y el fichero no
  cambian.
- **CA-29.** Con los empleados 1 (`ana@empresa.com`) y 2 (`luis@empresa.com`):
  `PUT /empleados/2` con `{"nombre": "Luis", "email": "ana@empresa.com", "cargo": "analista"}` →
  **409** `{"detail": "Ya existe un empleado con ese email"}`; lo mismo con `ANA@empresa.com` y lo
  mismo si el empleado 1 está dado de baja. El empleado 2 no cambia.

### F. Alta de contratos

- **CA-30 (registro de contrato, rúbrica).** Tras el alta de `EMPLEADO`,
  `POST /empleados/1/contratos` con `CONTRATO` → **201** y el cuerpo es exactamente
  `{"id_contrato": 1, "id_empleado": 1, "fecha_inicio": "2024-01-01", "fecha_fin": "2999-12-31", "salario_anual": 30000.0, "tipo": "temporal"}`.
  La lista `contratos` del fichero contiene ese objeto.
- **CA-31.** Con los empleados 1 y 2: contrato para el 1 → `id_contrato` 1; para el 2 → 2; para el
  1 → 3. Cada uno con su `id_empleado` correcto.
- **CA-32.** `POST /empleados/1/contratos` con `CONTRATO` + `"id_contrato": 99` +
  `"id_empleado": 999` → **201** con `id_contrato` 1 e `id_empleado` 1.
- **CA-33.** Con `{"fecha_inicio": "2024-01-01", "salario_anual": 25000, "tipo": "indefinido"}`
  (sin `fecha_fin`) → **201** con `fecha_fin` `null`; lo mismo con `"fecha_fin": null`. `indefinido`
  con `"fecha_fin": "2030-12-31"` → **201** con esa fecha. `CONTRATO` con `"tipo": "prácticas"` →
  **201** con `tipo` `"prácticas"` (con tilde).
- **CA-34.** `CONTRATO` con `tipo` `practicas`, `Temporal`, `fijo` o `""` → **422**; la lista
  `contratos` del fichero sigue vacía.
- **CA-35.** `tipo` `temporal` o `prácticas` sin `fecha_fin` o con `"fecha_fin": null` → **422** y
  el `msg` de algún error de `detail` contiene
  `fecha_fin es obligatoria en contratos temporales y de prácticas`. No se guarda nada.
- **CA-36.** Para cada `tipo`, `"fecha_inicio": "2024-06-01"` y `"fecha_fin": "2024-05-31"` →
  **422** y el `msg` de algún error contiene `fecha_fin debe ser igual o posterior a fecha_inicio`;
  no se guarda nada. Con `"fecha_fin": "2024-06-01"` (el mismo día) → **201**.
- **CA-37.** `salario_anual` `0`, `-1`, `-30000.5` o `"mucho"` → **422**; no se guarda nada.
  `salario_anual` `0.01` → **201** con `0.01`.
- **CA-38.** `CONTRATO` sin `fecha_inicio`, sin `salario_anual` o sin `tipo` → **422** con un error
  `missing` cuyo `loc` es `["body", "<campo>"]`; `fecha_inicio` `"2024-02-30"` o `fecha_fin`
  `"no-es-una-fecha"` → **422**. No se guarda nada.
- **CA-39.** `"fecha_inicio": "2999-01-01"`, `"fecha_fin": "2999-12-31"` → **201**. Dos contratos
  idénticos (mismas fechas) para el mismo empleado → **201** los dos, con `id_contrato` 1 y 2.
- **CA-40.** Sin empleados: `POST /empleados/999/contratos` con `CONTRATO` → **404**
  `{"detail": "Empleado no encontrado"}`; con cuerpo `{}` → **422**. El fichero no existe.
- **CA-41.** Tras `DELETE /empleados/1`, `POST /empleados/1/contratos` con `CONTRATO` → **409**
  `{"detail": "El empleado está dado de baja"}` y la lista `contratos` del fichero sigue vacía.
  Tras reactivarlo con `PUT` (`"activo": true`), el mismo `POST` → **201**.
- **CA-42.** Tras el alta de `EMPLEADO` y de dos contratos —`{"fecha_inicio": "2024-01-01", "fecha_fin": "2024-06-30", "salario_anual": 9000.5, "tipo": "prácticas"}`
  y `{"fecha_inicio": "2024-07-01", "salario_anual": 28000, "tipo": "indefinido"}`—, el fichero es
  JSON UTF-8 con exactamente
  `{"empleados": [<empleado 1>], "contratos": [<contrato 1>, <contrato 2>]}`, con fechas ISO, el
  segundo contrato con `"fecha_fin": null`, y su texto contiene literalmente `"prácticas"` y
  `"Ana García"` (sin escapes `\u`). La carpeta de `RUTA_DATOS` contiene solo `empleados.json`.

### G. Listado de contratos y persistencia de extremo a extremo

- **CA-43.** Con los empleados 1 y 2 y los contratos A (empleado 1), B (empleado 2) y C (empleado 1),
  creados en ese orden: `GET /empleados/1/contratos` → **200** con los `id_contrato` `[1, 3]`;
  `GET /empleados/2/contratos` → `[2]`.
- **CA-44.** Empleado sin contratos: `GET /empleados/1/contratos` → **200** `[]`.
- **CA-45.** `GET /empleados/999/contratos` → **404** `{"detail": "Empleado no encontrado"}`;
  `GET /empleados/abc/contratos` → **422**.
- **CA-46.** Con dos contratos del empleado 1, `DELETE /empleados/1` y después
  `GET /empleados/1/contratos` → **200** con los dos contratos idénticos a los de antes de la baja;
  la lista `contratos` del fichero tampoco cambia.
- **CA-47 (filtro `vencidos=true`).** Empleado 1 con: A `{"fecha_inicio": "2000-01-01", "fecha_fin": "2000-12-31", "salario_anual": 20000, "tipo": "temporal"}`
  (vencido); B `{"fecha_inicio": "2024-01-01", "fecha_fin": "2999-12-31", "salario_anual": 30000, "tipo": "temporal"}`
  (vigente); C `{"fecha_inicio": "2024-01-01", "salario_anual": 40000, "tipo": "indefinido"}` (sin
  fecha de fin). `GET /empleados/1/contratos?vencidos=true` → **200** con solo A (`[1]`).
- **CA-48.** Con los datos de CA-47: `?vencidos=false` → `[2, 3]`; sin parámetro → `[1, 2, 3]`.
- **CA-49 (frontera de «hoy»).** Con `storage.hoy` fijado a `2030-06-15` y el empleado 1 con D
  `{"fecha_inicio": "2030-01-01", "fecha_fin": "2030-06-15", "salario_anual": 20000, "tipo": "temporal"}`
  (termina hoy) y E igual pero con `"fecha_fin": "2030-06-14"` (terminó ayer):
  `?vencidos=true` → solo E; `?vencidos=false` → solo D.
- **CA-50.** `GET /empleados/1/contratos?vencidos=quizas` → **422**.
- **CA-51.** Alta de `EMPLEADO` y de `CONTRATO` en un arranque; en un segundo arranque con el mismo
  `RUTA_DATOS`, `GET /empleados` y `GET /empleados/1/contratos` devuelven lo mismo que en el
  primero.
- **CA-52.** Con el fichero escrito antes de arrancar:
  `{"empleados": [{"id": 5, "nombre": "Eva", "email": "eva@empresa.com", "cargo": "soporte", "activo": true}, {"id": 1, "nombre": "Ana García", "email": "ana@empresa.com", "cargo": "desarrollador", "activo": false}], "contratos": [{"id_contrato": 3, "id_empleado": 5, "fecha_inicio": "2024-01-01", "fecha_fin": null, "salario_anual": 30000.0, "tipo": "indefinido"}]}`:
  `GET /empleados` → ids `[1, 5]`; un alta con `luis@empresa.com` → `id` 6;
  `POST /empleados/5/contratos` con `CONTRATO` → `id_contrato` 4.

### H. Robustez de la entrada

Todos estos casos responden con un cuerpo JSON válido (`response.json()` no falla), nunca con 500,
y no guardan nada. En los casos de `PUT` y de contratos, el empleado 1 (`EMPLEADO`) existe antes de
la petición. Los cuerpos se envían como texto JSON literal (sección 7).

- **CA-53.** `POST /empleados/1/contratos` con el texto
  `{"fecha_inicio": "2024-01-01", "fecha_fin": "2999-12-31", "salario_anual": <X>, "tipo": "temporal"}`,
  con `<X>` igual a `NaN`, `Infinity`, `-Infinity` y `1e999` → **422**, y `detail` contiene un error
  con `loc` `["body", "salario_anual"]` cuyo `input` es, respectivamente, `"NaN"`, `"Infinity"`,
  `"-Infinity"` e `"Infinity"`.
- **CA-54.** → **422** con `detail` como lista de objetos con `type`, `loc` y `msg`:
  `POST /empleados` con `{"nombre": NaN, "email": "ana@empresa.com", "cargo": "analista"}` (el error
  de `loc` `["body", "nombre"]` tiene `input` `"NaN"`); con `"email": Infinity`; con
  `"cargo": -Infinity`; con el cuerpo `NaN`; con `{"otro": NaN}`. `PUT /empleados/1` con
  `EMPLEADO` + `"activo": NaN` (el empleado no cambia). `POST /empleados/1/contratos` con
  `CONTRATO` cambiando `fecha_inicio` por `NaN` o `tipo` por `Infinity`.
- **CA-55.** → **422** con `detail` como lista de objetos con `type`, `loc` y `msg`:
  `POST /empleados` con `"nombre": "\ud800"` (el error de `loc` `["body", "nombre"]` tiene `input`
  igual al texto de seis caracteres `\ud800`, en Python `"\\ud800"`); con
  `"email": "ana\ud800@empresa.com"`; con `"cargo": "\ud800"`; con el cuerpo `{"\ud800": "x"}`.
  `PUT /empleados/1` con `EMPLEADO` cambiando `nombre` por `"\ud800"` (el empleado no cambia).
  `POST /empleados/1/contratos` con `CONTRATO` cambiando `tipo` por `"\ud800"`.
- **CA-56.** `POST /empleados` con `EMPLEADO` + `"extra": NaN` + `"otro": "\ud800"` → **201** con
  el mismo cuerpo que CA-01; el fichero es JSON UTF-8 válido y no contiene las claves `extra` ni
  `otro`.

### I. Robustez del almacenamiento y concurrencia

- **CA-57.** Con `RUTA_DATOS` conteniendo antes de arrancar cada uno de estos contenidos:
  `{no es json`, un fichero vacío, `[]`, `{"empleados": []}`,
  `{"empleados": [{"id": 1}], "contratos": []}` o los bytes `b"\xc3\x28"` (UTF-8 no válido):
  entrar en `with TestClient(app)` lanza `RuntimeError` cuyo mensaje contiene `corrupto`, y los
  bytes del fichero no cambian.
- **CA-58.** (a) 20 `POST /empleados` simultáneos con emails distintos (`empleado<i>@empresa.com`)
  → todos **201**, los ids son exactamente `{1, …, 20}` y el fichero tiene 20 empleados con esos
  ids. (b) 10 `POST /empleados` simultáneos con el mismo email → exactamente uno **201** y nueve
  **409**; `GET /empleados` y el fichero tienen un solo empleado. (c) 20
  `POST /empleados/1/contratos` simultáneos → todos **201**, los `id_contrato` son exactamente
  `{1, …, 20}` y el fichero tiene 20 contratos.
- **CA-59.** Con `os.replace` sustituido para lanzar `PermissionError` en las dos primeras llamadas
  y llamar al `os.replace` real a partir de la tercera, y `time.sleep` sustituido para registrar
  sus argumentos: `POST /empleados` con `EMPLEADO` → **201**; `os.replace` se llamó 3 veces;
  `time.sleep` recibió `[0.05, 0.1]` (comparados con `pytest.approx`); el fichero contiene el
  empleado y la carpeta solo `empleados.json`.
- **CA-60.** Con `os.replace` lanzando siempre `PermissionError` y `time.sleep` registrando sus
  argumentos, cada una de estas peticiones → **500** `{"detail": "No se pudieron guardar los datos"}`,
  con 5 llamadas a `os.replace` en esa petición, `time.sleep` con `[0.05, 0.1, 0.2, 0.4]`
  (comparados con `pytest.approx`), ningún temporal en la carpeta y el fichero con los mismos bytes
  que antes (o sin existir). En (b), (c) y (d), el empleado 1 (`EMPLEADO`) se crea **antes** de
  sustituir `os.replace`:
  (a) `POST /empleados` sin datos previos → después, `GET /empleados` → `[]`;
  (b) `PUT /empleados/1` con `{"nombre": "Otro", "email": "otro@empresa.com", "cargo": "soporte"}`
  → `GET /empleados/1` devuelve los datos originales; (c) `DELETE /empleados/1` →
  `GET /empleados/1` sigue con `activo` `true`; (d) `POST /empleados/1/contratos` con `CONTRATO` →
  `GET /empleados/1/contratos` → `[]`.
- **CA-61.** Con `os.replace` lanzando siempre `OSError("disco lleno")`: `POST /empleados` →
  **500** `{"detail": "No se pudieron guardar los datos"}`; `os.replace` se llamó una sola vez y
  `time.sleep` ninguna; `GET /empleados` → `[]`; la carpeta queda vacía.
- **CA-62 (fichero que rompe los invariantes, las reglas de `fecha_fin` o el modelo `Empleado`).** Con
  `E1 = {"id": 1, "nombre": "Ana", "email": "ana@empresa.com", "cargo": "analista", "activo": true}`,
  `E2 = {"id": 2, "nombre": "Luis", "email": "luis@empresa.com", "cargo": "soporte", "activo": true}` y
  `C1 = {"id_contrato": 1, "id_empleado": 1, "fecha_inicio": "2024-01-01", "fecha_fin": null, "salario_anual": 30000.0, "tipo": "indefinido"}`
  (cada uno válido con su modelo y, `C1`, con las reglas de `fecha_fin`), y `RUTA_DATOS`
  conteniendo antes de arrancar cada uno de estos ficheros:
  (a) `{"empleados": [E1, <E2 con "id": 1>], "contratos": []}` (ids de empleado repetidos);
  (b) `{"empleados": [E1, <E2 con "email": "ANA@empresa.com" y "activo": false>], "contratos": []}`
  (email repetido sin distinguir mayúsculas, con uno de los dos de baja);
  (c) `{"empleados": [E1], "contratos": [C1, C1]}` (`id_contrato` repetidos);
  (d) `{"empleados": [E1], "contratos": [<C1 con "id_empleado": 2>]}` (contrato de un empleado que
  no existe);
  (e) `{"empleados": [E1], "contratos": [<C1 con "tipo": "temporal">]}` (`temporal` con
  `"fecha_fin": null`);
  (f) `{"empleados": [E1], "contratos": [<C1 con "tipo": "prácticas" y sin la clave "fecha_fin">]}`
  (`prácticas` sin `fecha_fin`);
  (g) `{"empleados": [E1], "contratos": [<C1 con "fecha_inicio": "2024-06-01" y "fecha_fin": "2024-05-31">]}`
  (`fecha_fin` anterior a `fecha_inicio`, en un `indefinido`);
  (h) `{"empleados": [<E1 sin la clave "activo">], "contratos": []}` (empleado sin `activo`, que no
  tiene valor por defecto, N-20):
  entrar en `with TestClient(app)` lanza `RuntimeError` cuyo mensaje contiene `corrupto`, y los
  bytes del fichero no cambian. En cambio, con `{"empleados": [E1, E2], "contratos": [C1]}` y con
  `{"empleados": [E1], "contratos": [<C1 con "tipo": "temporal" y "fecha_fin": "2024-01-01">]}`
  (`temporal` que termina el mismo día en que empieza) entrar en `with TestClient(app)` no lanza
  ninguna excepción.
- **CA-63 (lecturas en exclusión mutua).** Preparación de cada caso, con objetos nuevos:
  `storage.CERROJO` sustituido por un cerrojo espía que envuelve un `threading.Lock` real: su
  `__enter__`, **antes** de adquirir el real, activa un `threading.Event` `lector_esperando` si el
  real ya está tomado (`locked()`); su `__exit__` lo libera sin suprimir excepciones. `os.replace`
  sustituido por una función que activa un `threading.Event` `escritor_dentro`, espera a
  `lector_esperando` (como máximo 5 s) y lanza `OSError("disco lleno")`. Desarrollo: se lanza la
  escritura en un hilo, se espera a `escritor_dentro` (como máximo 5 s) y entonces se lanza la
  lectura en otro hilo. Resultado: la escritura → **500**
  `{"detail": "No se pudieron guardar los datos"}`; la lectura → **200** con el estado anterior a
  la escritura; y `lector_esperando` está activado (la lectura esperó al cerrojo mientras la
  escritura lo tenía). Los tiempos máximos son solo una red de seguridad: con una implementación
  correcta no se agotan. En (b) y (c), el empleado 1 (`EMPLEADO`) se crea **antes** de las
  sustituciones:
  (a) `POST /empleados` con `EMPLEADO` y `GET /empleados` → `[]`;
  (b) `DELETE /empleados/1` y `GET /empleados/1` → empleado con `activo` `true`;
  (c) `POST /empleados/1/contratos` con `CONTRATO` y `GET /empleados/1/contratos` → `[]`.

### J. Cuerpos que no son UTF-8

El cuerpo es siempre los bytes `b"\xc3\x28"` (UTF-8 no válido), enviados como indica la sección 7.
En los casos de `PUT` y de contratos, el empleado 1 (`EMPLEADO`) existe antes de la petición. Ningún
caso responde 500 ni guarda nada: el empleado 1 no cambia y el fichero conserva sus bytes (o sigue
sin existir).

- **CA-64.** `POST /empleados`, `PUT /empleados/1` y `POST /empleados/1/contratos`, cada uno con
  `Content-Type: text/plain` y con `Content-Type: application/octet-stream` → **422**; la respuesta
  es JSON válido, `detail` es una lista de objetos con `type`, `loc` y `msg`, y algún error tiene
  `input` igual al texto de cinco caracteres `\xc3(` (en Python, `"\\xc3("`): los bytes convertidos
  según RN-19.
- **CA-65.** Los mismos tres endpoints con `Content-Type: application/json` → **400**
  `{"detail": "There was an error parsing the body"}` (M-400, comportamiento por defecto de
  FastAPI).

## 9. Fuera de alcance

- Modificar, borrar o consultar un contrato suelto (`PUT`/`PATCH`/`DELETE` de contratos,
  `GET /contratos/...`) y listar todos los contratos de la empresa.
- Borrado físico de empleados y `PATCH` de empleados.
- Comprobar solapamientos entre contratos de un empleado (D-15).
- Incluir los contratos en el detalle del empleado (D-20) o un campo `vencido` en la salida.
- Cerrar o modificar contratos al dar de baja a un empleado (D-23).
- Paginación, ordenación configurable, búsqueda por texto y filtros distintos de `cargo`, `activo` y
  `vencidos`.
- Autenticación, autorización, CORS, HTTPS y límites de peticiones.
- Base de datos u otro almacenamiento; varios procesos o *workers* escribiendo en el mismo fichero
  (la exclusión mutua es dentro de un proceso, N-12); durabilidad ante cortes de corriente (`fsync`);
  copias de seguridad y versionado del formato del fichero.
- Traducir los mensajes de validación de Pydantic, que quedan en inglés.
- Logging, métricas, Docker y despliegue.

## 10. Dudas abiertas y suposiciones

### 10.1 Resueltas por las «Decisiones del humano» (aplicadas en esta spec)

| D | Pregunta | Decisión aplicada | Dónde |
|---|---|---|---|
| D-01 | ¿`fecha_fin` puede faltar? ¿Debe ser ≥ `fecha_inicio`? | Opcional solo en `indefinido` (`null` = sin fin); obligatoria en `temporal` y `prácticas` (ausente o `null` → 422); si viene, ≥ `fecha_inicio` (si no, 422) | 3.2, RN-10, CA-33, CA-35, CA-36 |
| D-02 | ¿Qué es «vencido»? | Con `fecha_fin` y `fecha_fin < hoy`; termina hoy = vigente; sin `fecha_fin` nunca vence; `vencidos` opcional (sin él, todos) | RN-11, CA-47–CA-49 |
| D-03 | ¿Email único? | Sí, entre todos (también de baja), sin distinguir mayúsculas; 409 en alta y `PUT`; `PUT` con su propio email, válido | RN-04, CA-09, CA-17, CA-23, CA-29 |
| D-04 | ¿Contrato para un empleado de baja o inexistente? | Baja → 409 `El empleado está dado de baja`; inexistente → 404; el `GET` funciona con empleados de baja | RN-09, CA-40, CA-41, CA-46 |
| D-05 | ¿`id` entero o UUID? | Entero autoincremental desde 1, sin reutilizar; al arrancar, máximo + 1; `id_contrato` con contador global | RN-01, CA-02, CA-31, CA-52 |
| D-06 | ¿Qué hace el `PUT`? | Sustitución de `nombre`, `email` y `cargo`; `activo` opcional; nunca cambia `id`; 200 / 404 / 422 | RN-07, CA-22–CA-28 |
| D-07 | ¿Qué devuelve el `DELETE`? ¿Y repetido? | 200 con el empleado (`activo=false`); repetido, 200; inexistente, 404 | RN-06, CA-14–CA-16 |
| D-08 | ¿Se combinan `cargo` y `activo`? | Sí, con Y; sin filtros, todos (incluidos los de baja); `cargo` fuera del enum → 422 | RN-08, CA-18–CA-21 |
| D-09 | ¿`id_empleado` en el cuerpo del `POST` de contratos? | No: solo en la ruta; la salida sí lo lleva | 3.2, CA-32 |
| D-10 | ¿Contratos de un empleado inexistente o sin contratos? | 404; sin contratos, 200 con `[]` | CA-44, CA-45 |
| D-11 | ¿`salario_anual` > 0? | Sí; si no, 422 | 3.2, CA-37 |
| D-12 | ¿Validaciones de `nombre`? | No vacío y 100 caracteres como máximo | RN-03, CA-07, CA-08 |
| D-13 | ¿`id`/`activo`/`id_contrato` en las altas? | No están en la entrada: se ignoran; todo alta empieza con `activo=true` | RN-02, CA-03, CA-32 |
| D-14 | ¿Valores exactos de los enums? | Los del enunciado, en minúsculas; `prácticas` con tilde; otro valor → 422 | Sección 4, CA-04, CA-05, CA-33, CA-34 |
| D-15 | ¿Contratos solapados? | Permitidos, no se comprueba | RN-10, CA-39, sección 9 |
| D-16 | ¿Orden de los listados? | Por `id` y por `id_contrato` ascendentes | RN-12, CA-02, CA-43, CA-52 |
| D-17 | ¿Fichero inexistente o corrupto al arrancar? | Inexistente: datos vacíos, se crea al primer guardado. Corrupto (definido en RN-14, N-10 y N-18): error al arrancar sin sobrescribirlo | RN-14, CA-10, CA-57, CA-62 |
| D-18 | ¿Qué devuelve el `POST` de contratos? | 201 con el contrato, incluidos `id_contrato` e `id_empleado` | CA-30 |
| D-19 | ¿Mensaje del 404? | `Empleado no encontrado` en los cinco endpoints con `{id}` | 3.3, CA-12, CA-16, CA-27, CA-40, CA-45 |
| D-20 | ¿El detalle incluye contratos? | No | 3.1, CA-11 |
| D-21 | ¿Formato de los listados? | Lista JSON directa, sin paginación | Sección 5 |
| D-22 | ¿`PUT` sobre un empleado de baja? | Sí; sigue de baja salvo `"activo": true` | RN-07, CA-24, CA-25 |
| D-23 | ¿Qué pasa con los contratos al dar de baja? | Nada | RN-06, CA-46 |
| D-24 | ¿Mayúsculas del email? | Se acepta la normalización de `EmailStr` (dominio en minúsculas); los tests usan minúsculas | RN-05 (sin CA propio) |
| D-25 | ¿Nombre solo con espacios? | Se recorta; si queda vacío, 422; el límite se aplica tras recortar | RN-03, CA-07, CA-08 |
| D-26 | ¿`fecha_inicio` futura? | Permitida | CA-39 |
| D-27 | ¿Concurrencia y guardado atómico? | Exclusión mutua en cada escritura (y en las lecturas, N-11); temporal en la misma carpeta + `os.replace` | RN-15, RN-18, CA-42, CA-58, CA-63 |
| D-28 | ¿Ids no válidos en la ruta? | No numérico → 422; número inexistente (incluidos 0 y negativos) → 404 | Sección 5, CA-12, CA-13, CA-45 |
| D-29 | ¿Números no finitos? | `salario_anual` finito: `NaN`, infinitos y `1e999` → 422 | 3.2, CA-53 |
| D-30 | ¿500 por la entrada? | Nunca: `NaN` o infinito en cualquier campo → 422 con el formato habitual; un cuerpo no UTF-8 → 422 (o 400 por defecto de FastAPI si se envía como JSON) (N-14) | RN-19, CA-53, CA-54, CA-64, CA-65 |
| D-31 | ¿Test de la frontera de «vencido»? | Tests con el día fijado; el punto de sustitución es `storage.hoy()` (ver N-05) | RN-11, sección 7, CA-49 |
| D-32 | ¿Fallo transitorio de `os.replace` en Windows? | Hasta 5 intentos con pausa creciente; si sigue fallando, se borra el temporal, se deshace el cambio y 500; otro `OSError` no se reintenta; ningún `GET` ve el cambio deshecho (N-11) | RN-16, RN-17, RN-18, CA-59–CA-61, CA-63 |
| D-33 | ¿Cadenas no representables en UTF-8? | Sustituto suelto en un campo de texto → 422, nunca 500, sin guardar; el manejador del 422 las convierte a texto representable | RN-19, RN-20, CA-55 |
| D-34 | ¿Todo lo demás? | Comportamiento por defecto de FastAPI y Pydantic v2 | RN-21, RN-22, CA-33, CA-56 |

### 10.2 Dudas de la versión 1, resueltas por el humano (aplicadas en la versión 2)

| N | Pregunta | Resolución del humano | Decisión aplicada |
|---|---|---|---|
| N-01 | En el `PUT`, ¿`"activo": null` es «no cambiar» o un error? | Confirmada | Equivale a no enviarlo: `activo` no cambia (RN-07, CA-25). |
| N-02 | Si una petición tiene varios problemas, ¿qué error gana? | Confirmada | 422 → 404 → 409, el orden natural de FastAPI (RN-13). |
| N-03 | ¿Mensaje del 409 por email repetido? (D-03 lo delega en el arquitecto) | Confirmada | `Ya existe un empleado con ese email` (M-409-EMAIL). |
| N-04 | ¿Mensajes de los 422 de `fecha_fin`? | Confirmada | M-422-1 y M-422-2 (sección 3.3); Pydantic les antepone `Value error, `, así que los tests comprueban que el `msg` los **contiene**. |
| N-05 | ¿Dónde se sustituye «hoy»? (D-31 lo delega) | Confirmada | En `storage.hoy()`, que **ya está en el esqueleto** con cuerpo `return date.today()`, para que los tests de CA-49 fallen en la fase roja por una aserción y no por `AttributeError` (sección 7). |
| N-06 | D-32 dice «la API responde 500», sin mensaje. ¿Cuál? | Confirmada | `{"detail": "No se pudieron guardar los datos"}` (M-500), como respuesta controlada (no una excepción sin capturar). |
| N-07 | D-32: ante otro `OSError`, ¿se deshace también el cambio y se borra el temporal? | Confirmada | Sí: `guardar()` lo propaga sin reintentar ni pausar, se borra el temporal, se deshace el cambio y se responde 500 M-500 (RN-16, RN-17, CA-61). |
| N-08 | D-32: ¿cuánto duran las pausas «breves y crecientes»? | Confirmada | 0,05 s, 0,1 s, 0,2 s y 0,4 s (0,75 s en total), con `time.sleep` (RN-16). |
| N-09 | Si un alta se deshace por un fallo de guardado, ¿su id se puede volver a asignar? | Confirmada | Sí: el id se calcula como máximo + 1 y ese alta nunca llegó a existir para el cliente (RN-01). |
| N-10 | D-17: ¿qué es un fichero «corrupto»? ¿Qué excepción se lanza? | **Corregida** | Lo propuesto en la v1 (no es UTF-8, no es JSON, no tiene la forma `{"empleados": [...], "contratos": [...]}` o algún elemento no valida con su modelo de salida) **más** un fichero que rompe los invariantes de la API: ids de empleado repetidos, `id_contrato` repetidos, emails repetidos (sin distinguir mayúsculas, D-03) o contratos de un empleado que no existe. Mismo tratamiento (D-17): `RuntimeError` con `corrupto` y la ruta, sin sobrescribir el fichero. Aplicada en RN-14 y CA-62; sale de «Fuera de alcance». |
| N-11 | D-27: ¿las lecturas también van en exclusión mutua? | **Corregida** | Sí: los `GET` también toman el cerrojo y devuelven copias hechas con el cerrojo tomado, para que un `GET` nunca vea un cambio que después se deshace (D-32). `CERROJO = threading.Lock()` se añade al esqueleto de `app/storage.py`, como `hoy()`, para que los tests lo sustituyan sin `raising=False`. Aplicada en RN-18, sección 7 y CA-63, que comprueba de forma determinista que la lectura espera al cerrojo y no ve el cambio deshecho. Que la respuesta se construya con copias no se puede comprobar por HTTP de forma determinista: queda como regla (RN-18). |
| N-12 | D-27: ¿la exclusión mutua cubre varios procesos o *workers*? | Confirmada | No: un cerrojo dentro del proceso; varios procesos quedan fuera de alcance (RN-18, sección 9). El `README.md` documenta que la API está pensada para un solo proceso y que con varios *workers* no se garantiza la exclusión mutua. |
| N-13 | ¿Un `DELETE` repetido o un `PUT` sin cambios reales escriben el fichero? | Confirmada | Sí: toda petición de escritura válida guarda, sin comprobar si algo cambió (RN-14). |
| N-14 | D-30/D-33: ¿cómo se representan en el 422 los valores no serializables? | **Completada** | Lo propuesto en la v1 (`NaN` → `"NaN"`, infinito → `"Infinity"` / `"-Infinity"`, cadenas no codificables → escapes con `backslashreplace`, también en claves y en `msg`) **más** los valores `bytes`, que se decodifican como UTF-8 con `backslashreplace`: un cuerpo no UTF-8 enviado como `text/plain` o `application/octet-stream` da 422, no 500 (D-30). El mismo cuerpo enviado como `application/json` da 400 `{"detail": "There was an error parsing the body"}`, comportamiento por defecto de FastAPI (comprobado con FastAPI 0.165.2). Aplicada en 3.3 (M-400), sección 5, RN-19, CA-64 y CA-65. |
| N-15 | D-30/D-33 dicen «cualquier campo del cuerpo». ¿Incluye campos desconocidos? | Confirmada | No: «campo» es un campo del modelo. Los desconocidos se ignoran (D-34) aunque traigan `NaN` o sustitutos, y el alta es válida (RN-21, CA-56). |
| N-16 | ¿Falta alguna dependencia en `pyproject.toml`? | Confirmada | No: `threading`, `os`, `time`, `json` y `tempfile` son de la biblioteca estándar, y `httpx` (para `TestClient`) ya está en el grupo `dev`. |

### 10.3 Dudas de la versión 2, resueltas por el humano (aplicadas en la versión 3)

| N | Pregunta | Resolución del humano | Decisión aplicada |
|---|---|---|---|
| N-17 | N-11: ¿`cargar()` y `guardar()` toman también el cerrojo? | Confirmada | No. `cargar()` se ejecuta en el lifespan, antes de atender peticiones, y `guardar()` siempre la llama un endpoint que ya tiene el cerrojo; como `threading.Lock` no es reentrante, tomarlo dentro de `guardar()` bloquearía la petición para siempre. Se mantiene lo que ya decían RN-18 y T-02. |
| N-18 | N-10: ¿cuenta como corrupto un contrato del fichero que incumple las reglas de `fecha_fin` de D-01 (`temporal` o `prácticas` sin `fecha_fin`, o `fecha_fin < fecha_inicio`)? | **Corregida** | Sí, por coherencia con N-10: el fichero no puede contener nada que la API no habría guardado. La v2 suponía que no. Un contrato `temporal` o `prácticas` sin `fecha_fin` (la clave falta o vale `null`), o con `fecha_fin` anterior a `fecha_inicio` (de cualquier `tipo`), hace que el fichero esté corrupto y recibe el mismo tratamiento (D-17): `RuntimeError` con `corrupto` y la ruta, y el fichero no se modifica. Una `fecha_fin` igual a `fecha_inicio` es válida, como en el alta. Aplicada en RN-14 (condición 3), CA-62 (casos e, f y g, y un caso válido nuevo) y T-02. |

### 10.4 Dudas de las versiones 3 y 4, resueltas por el humano (aplicadas en la versión 4)

| N | Pregunta | Resolución del humano | Decisión aplicada |
|---|---|---|---|
| N-19 | N-18: ¿está corrupto un elemento del fichero con claves que la API no escribe (por ejemplo, `"extra": 1` en un empleado) o al que le falta una clave que la API siempre escribe (por ejemplo, un `indefinido` sin la clave `fecha_fin`, cuando la API escribe `"fecha_fin": null`)? | Confirmada | No. Al cargar se aplica el comportamiento por defecto de Pydantic v2 (D-34): las claves desconocidas se ignoran (y desaparecen en el siguiente guardado) y las que faltan toman el valor por defecto de su campo si lo tiene (`fecha_fin` de `Contrato` vale `null`; en un `temporal` o `prácticas` eso lo deja corrupto por la condición 3 de RN-14, CA-62 (f)); si no lo tiene, el elemento no valida (condición 3). Solo es corrupto lo que enumera RN-14. Se mantiene lo que ya decía RN-14; sin CA propio y sin cambios en reglas, CA ni tareas. |
| N-20 | Planteada por el arquitecto en la versión 4, a raíz de N-19: ¿tiene `activo` valor por defecto en el modelo de salida `Empleado`? Es decir, ¿está corrupto un empleado del fichero sin la clave `activo`? | Confirmada | `Empleado` no tiene valor por defecto para `activo` (el `true` del alta lo pone el servidor, RN-02). Por N-19, un empleado del fichero sin la clave `activo` no valida con su modelo de salida y el fichero está corrupto (condición 3 de RN-14), con el mismo tratamiento (D-17): `RuntimeError` con `corrupto` y la ruta, y el fichero no se modifica. Aplicada en 3.1 (salida `Empleado`), RN-14 (condición 3) y CA-62 (caso h). Sin cambios en tareas: T-02 ya cubre CA-62. |

### 10.5 Dudas abiertas de la versión 4

No hay dudas abiertas.

## 11. Trazabilidad con la rúbrica

★ = CA de las 4 pruebas obligatorias del criterio 5 (nombres fijados en `.claude/agents/tester.md`).

| Criterio de evaluación | CA que lo cubren |
|---|---|
| 1. Modelo Empleado (campos `id`, `nombre`, `email`, `cargo` enum y `activo`; rechaza email inválido y cargo fuera del enum) | CA-01 ★, CA-03, CA-04, CA-05 ★, CA-06, CA-07, CA-08, CA-09, CA-11, CA-17, CA-28, CA-29 |
| 2. Modelo Contrato (`id_contrato`, `id_empleado`, `fecha_inicio`, `fecha_fin`, `salario_anual`, `tipo` enum) y relación con un empleado existente | CA-30 ★, CA-31, CA-32, CA-33, CA-34, CA-35, CA-36, CA-37, CA-38, CA-39, CA-40, CA-41, CA-43 |
| 3. Endpoints CRUD de empleados (POST 201, GET lista, GET por id con 404, PUT, DELETE) | POST: CA-01 ★, CA-02, CA-09 · GET lista: CA-18, CA-19 ★, CA-20, CA-21 · GET por id: CA-11, CA-12, CA-13 · PUT: CA-22–CA-29 · DELETE: CA-14–CA-17 |
| 4. Endpoints de contratos (`POST` y `GET /empleados/{id}/contratos` con `vencidos=true`, contra un empleado real) | CA-30 ★, CA-40, CA-41, CA-43, CA-44, CA-45, CA-46, CA-47, CA-48, CA-49, CA-50 |
| 5. Pruebas con pytest y TestClient (al menos 4, todas en verde) | ★ CA-01 → `test_alta_empleado_correcta` · ★ CA-05 → `test_alta_empleado_rechazada` · ★ CA-19 → `test_listado_filtra_por_cargo_y_activo` · ★ CA-30 → `test_registrar_contrato_empleado_existente` |
| Sin criterio propio: persistencia que pide el enunciado y decisiones de robustez (D-17, D-27, D-29 a D-33) | CA-10, CA-42, CA-51, CA-52, CA-53, CA-54, CA-55, CA-56, CA-57, CA-58, CA-59, CA-60, CA-61, CA-62, CA-63, CA-64, CA-65 |
