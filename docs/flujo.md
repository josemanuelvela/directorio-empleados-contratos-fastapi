# Flujo de trabajo con agentes

Este documento explica cómo se ha construido el proyecto con un equipo de subagentes de IA: qué
agentes hay, por qué se ha organizado así, qué hace el humano en cada fase y qué resultado dio cada
una. Lo mantiene el humano; ningún agente lo modifica.

## 1. El sistema de agentes

| Fichero | Qué es |
|---|---|
| `docs/enunciado.md` | Entrada del arquitecto: el enunciado y la rúbrica, más las 34 «Decisiones del humano» sobre lo que el enunciado no concreta (resumen en la sección 3) |
| `AGENTS.md` | Reglas del proyecto para cualquier agente: stack, entorno, carpetas, comandos, reglas en tres niveles (siempre / preguntar antes / nunca) y orquestación |
| `CLAUDE.md` | Importa `AGENTS.md` (`@AGENTS.md`) para Claude Code, más dos notas propias del arnés |
| `.claude/agents/arquitecto.md` | Convierte el enunciado en spec, tareas, `pyproject.toml`, `README.md` y esqueleto |
| `.claude/agents/tester.md` | Escribe los tests antes que el código y comprueba que fallan (fase roja) |
| `.claude/agents/desarrollador.md` | Implementa hasta que pasan todos los tests (fase verde), con mypy y Ruff limpios |
| `.claude/agents/qa-tester.md` | Revisor de solo lectura: audita código y tests contra la spec, la rúbrica y `AGENTS.md` |
| `.claude/settings.json` | Configuración de Claude Code: permisos que imponen parte de las reglas (qué comandos se permiten y cuáles se bloquean) y commits sin atribución de Claude |

```text
                          ┌─ cadena: un solo prompt ─┐
enunciado → arquitecto ─▶ humano → tester → desarrollador → qa-tester ─▶ humano → entrega
               ▲          revisa      ▲           ▲             │        revisa
               └── spec ──────────────┴── tests ──┴── código ───┘  (máximo 3 vueltas)
```

## 2. Decisiones y su motivo

| Decisión | Motivo |
|---|---|
| Patrón **secuencial** (SDD: spec → tests → código → revisión) | Cada fase necesita la salida de la anterior, así que no se puede paralelizar; tampoco hay tipos de petición distintos que justifiquen un enrutamiento |
| El arquitecto se lanza **solo** y el humano revisa la spec antes de seguir | Es el punto de control más importante (guía del módulo 2, sección 4): corregir la spec cuesta minutos; corregir tests y código, mucho más |
| **Tester → desarrollador → QA encadenados** en un solo prompt, parando si una fase no termina bien | La guía (sección 3) permite que la sesión principal encadene fases. Ahorra prompts sin perder control: cada fase tiene una condición de «termina bien», las dudas paran la cadena, y un commit por fase conserva la prueba de la fase roja. Los subagentes siguen sin lanzarse entre ellos |
| **Bucle automático** ante un KO del QA, solo para hallazgos de tests o de código | Es el bucle de agentes de la clase 5: el QA devuelve el trabajo a quien lo hizo sin intervención humana. Los hallazgos de spec paran el bucle porque la spec es la fuente de verdad y solo cambia con revisión humana |
| La **spec es la fuente de verdad** y lleva una tabla de trazabilidad con la rúbrica | Cada criterio de aceptación es un test; la tabla garantiza que ningún criterio de evaluación queda sin cubrir |
| **34 decisiones funcionales tomadas antes de lanzar al arquitecto**, en `docs/enunciado.md` (resumen en la sección 3) | Son 28 decisiones sobre puntos que el enunciado no concreta y 6 sobre robustez (concurrencia, valores no finitos, Unicode y fallos de disco en Windows). Decidirlos antes fija lo que comprueban la rúbrica y los tests (códigos, mensajes, filtros, validaciones) y ahorra vueltas al bucle de dudas. El arquitecto las aplica y las registra como resueltas |
| Las dudas nuevas se cierran **a través del arquitecto** | Cada decisión del humano queda escrita en la spec y no solo en la conversación |
| Si cambia la spec de algo ya implementado, el arquitecto **crea tareas nuevas** | No se reescribe la historia de lo que ya está hecho |
| **Cuatro agentes** con zonas de escritura separadas | Cada uno recibe solo lo que necesita; el tester no ve la implementación y el revisor no puede editar |
| Revisor (**qa-tester**) de solo lectura y con contexto limpio | Quien ha hecho el trabajo tiende a darlo por bueno; un revisor que no ha visto el proceso es más exigente |
| **Máximo 3 vueltas** de QA | Un bucle de agentes sin límite consume muchos tokens y no garantiza terminar; con el bucle automático, el límite es imprescindible (clase 5) |
| Modelos: `opus` para el arquitecto, `sonnet` para los demás | Planificar exige más razonamiento; ejecutar y auditar, menos |
| **Ningún agente instala paquetes**: lo hace el humano | Evita que entre una dependencia no revisada; `settings.json` lo bloquea, no solo el texto |
| Permisos reales en `.claude/settings.json` | Una regla en `AGENTS.md` es una instrucción que el modelo puede saltarse; un `deny` lo impide |
| Commits **sin atribución de Claude** (`attribution` vacío en `.claude/settings.json`) | La autoría del código y de las decisiones es del alumno; el uso de agentes ya queda explicado en este documento y en el arnés |
| **uv** y `pyproject.toml`; `requirements.txt` generado al final | uv crea entornos reproducibles con `uv.lock`; el enunciado pide `requirements.txt` en la entrega |
| Python **3.13** | El enunciado admite 3.13 o 3.14; 3.13 es la rama estable de seguridad |
| **Ruff** configurado en `pyproject.toml` | El linter es determinista y el agente probabilístico: el estilo lo comprueba Ruff, no el modelo |
| mypy con `disallow_untyped_defs = true` | La regla «anotaciones de tipo completas» de `AGENTS.md` la comprueba mypy, que es determinista, y no solo el QA leyendo el código |
| Código de entrega: tipos completos, `response_model` y docstrings | La rúbrica no puntúa el estilo, pero se entrega código limpio sin depender de un refactor posterior |
| Persistencia en un único `empleados.json` con ruta calculada con `Path(__file__)` | Cumple el enunciado; los tests cambian la ruta por un fichero temporal y nunca tocan los datos reales |
| Sin skills ni MCP | La actividad no los necesita: no hay base de datos ni servicios externos, y ningún procedimiento se repite entre proyectos |
| `AGENTS.md` por debajo de 150 líneas | Se carga en todas las sesiones; lo que solo necesita un agente va en su fichero (por ejemplo, el `pyproject.toml` en `arquitecto.md`) |

## 3. Decisiones funcionales previas

Resumen de las 34 decisiones del humano. El texto completo, que es el que lee el arquitecto, está en
la sección «Decisiones del humano» de `docs/enunciado.md`: si una cambia, se cambia allí y aquí.

| # | Decisión |
|---|---|
| 1 | `fecha_fin` opcional solo en `indefinido` (`None` = sin fecha de fin); obligatoria en `temporal` y `prácticas` (si falta o es `null`, 422); si viene, igual o posterior a `fecha_inicio` (si no, 422) |
| 2 | Vencido = con `fecha_fin` y `fecha_fin < date.today()`. Filtro `vencidos` opcional: sin parámetro, todos; `true`, vencidos; `false`, no vencidos |
| 3 | Email único entre todos los empleados, también los de baja, sin distinguir mayúsculas: alta o `PUT` con un email de otro empleado, 409 |
| 4 | Contrato para un empleado dado de baja: 409 con `"El empleado está dado de baja"` |
| 5 | `id` e `id_contrato` enteros autoincrementales desde 1, sin reutilizar; al arrancar, el máximo guardado + 1 |
| 6 | `PUT`: sustitución completa de `nombre`, `email` y `cargo`, y `activo` opcional (si viene, se aplica: `true` reactiva y `false` da de baja, como el `DELETE`); nunca cambia `id` |
| 7 | `DELETE`: 200 con el empleado; repetirlo también da 200; inexistente, 404 |
| 8 | Filtros `cargo` y `activo` combinados con Y; sin filtros, todos, incluidos los de baja |
| 9 | `id_empleado` solo en la ruta del alta de contratos, no en el cuerpo |
| 10 | Contratos de un empleado inexistente: 404; si no tiene contratos, lista vacía |
| 11 | `salario_anual` mayor que 0 |
| 12 | `nombre` no vacío y de 100 caracteres como máximo |
| 13 | `id`, `activo` e `id_contrato` se ignoran en las altas; todo empleado nuevo empieza con `activo=true` |
| 14 | Enums con los valores del enunciado, en minúsculas (`manager`, `prácticas` con tilde…); otro valor, 422 |
| 15 | Contratos solapados permitidos (fuera de alcance) |
| 16 | Listados ordenados por identificador ascendente |
| 17 | JSON inexistente: datos vacíos; corrupto: error al arrancar, sin sobrescribirlo |
| 18 | `POST` de contratos: 201 con el contrato creado |
| 19 | Mensaje del 404: `"Empleado no encontrado"`, el mismo en todos los endpoints |
| 20 | El detalle del empleado no incluye sus contratos |
| 21 | Listados como lista JSON directa, sin paginación |
| 22 | `PUT` sobre un empleado dado de baja: permitido; sigue de baja salvo que incluya `"activo": true` |
| 23 | Dar de baja a un empleado no modifica sus contratos |
| 24 | Email: se acepta la normalización de `EmailStr` (dominio en minúsculas) |
| 25 | `nombre`: se recortan los espacios de los extremos; si queda vacío, 422 |
| 26 | `fecha_inicio` futura: permitida |
| 27 | Escrituras en exclusión mutua y guardado atómico (temporal + `os.replace`): la concurrencia no corrompe el JSON ni repite ids |
| 28 | Id no numérico en la ruta: 422; número inexistente (incluidos 0 y negativos): 404 |
| 29 | `salario_anual` finito: `NaN`, infinitos y desbordes (`1e999`) dan 422 |
| 30 | Ninguna entrada del cliente provoca un 500: `NaN` o infinito en cualquier campo del cuerpo, 422 |
| 31 | Tests de la frontera de «vencido» con el día de hoy fijado (termina hoy = vigente; terminó ayer = vencido) |
| 32 | Si `os.replace` falla con `PermissionError`, hasta 5 intentos con pausa creciente; si sigue fallando, se borra el temporal, se deshace el cambio en memoria y 500 |
| 33 | Un sustituto Unicode suelto (`\ud800`) en un campo de texto da 422, nunca 500, y no se guarda nada |
| 34 | Todo lo no previsto: comportamiento por defecto de FastAPI y Pydantic v2 |

## 4. Paso a paso

Cada fase termina con un commit, para que el historial muestre qué produjo cada agente. Los hace el
humano, salvo en la cadena del paso 4, donde los hace la sesión principal al cerrar cada fase.
Los prompts son cortos porque el contexto está en los ficheros; todos terminan en «y para».

### 0. Preparación (humano)

1. `git init`, `.gitignore` y los ficheros del sistema de agentes (`AGENTS.md`, `CLAUDE.md`,
   `.claude/`) y de `docs/` (`enunciado.md` y este fichero). Commit: «Inicio».
2. Estudio funcional del enunciado: decidir los puntos que no concreta y añadirlos a la sección
   «Decisiones del humano» de `docs/enunciado.md` (sección 3 de este fichero). Van en el mismo
   commit «Inicio».
3. Abrir Claude Code en la carpeta del proyecto: `claude`.

### 1. Arquitecto: primera versión de la spec

> Lanza el subagente arquitecto para analizar `docs/enunciado.md`. Cuando termine, muéstrame su
> informe completo y para.

Revisar la spec, las tareas, la tabla de trazabilidad con la rúbrica, `pyproject.toml` y
`README.md`. En «Dudas abiertas», comprobar que las 34 decisiones previas aparecen como resueltas
y aplicadas, y decidir solo las dudas **nuevas**. Commit: «Arquitecto v1».

### 2. Arquitecto: aplicar las decisiones (solo si hay dudas nuevas; se repite hasta que no queden)

> He revisado la spec. Decisiones: D-01: … D-02: … Lanza el subagente arquitecto para que
> actualice la spec y las tareas y marque estas dudas como resueltas, con la decisión tomada.
> Cuando termine, muéstrame qué ha cambiado y para.

Se sale del bucle cuando «Dudas abiertas» no tiene ninguna sin resolver. Commit: «Arquitecto vN».

### 3. Entorno (humano, en su propia terminal)

```powershell
uv python install 3.13      # instalar Python 3.13 si no está (una vez)
uv python pin 3.13          # fijar la versión del proyecto (crea .python-version)
uv sync                     # crear el .venv e instalar las dependencias (crea uv.lock)
```

`settings.json` impide que los agentes ejecuten estos comandos. Commit: «Humano: entorno».

### 4. Cadena tester → desarrollador → qa-tester, con bucle automático (un solo prompt)

> He revisado la spec y he creado el entorno. Ejecuta la cadena tester → desarrollador → qa-tester
> siguiendo «Subagentes y orquestación» de `AGENTS.md`, incluido el bucle automático de correcciones
> del QA (máximo 3 vueltas), con un commit al cerrar cada fase. Para en los casos que indica
> `AGENTS.md` y muéstrame el informe. Al final, muéstrame el resultado de cada fase y de cada vuelta,
> y el último informe completo del QA, y para.

La sesión principal hace los commits de cada fase: «Tester: fase roja», «Desarrollador: verde»,
«QA vuelta 1» y, si hay KO de tests o de código, los de cada corrección y vuelta («Tester: corrección
vuelta N», «Desarrollador: corrección vuelta N», «QA vuelta N»). Claude Code pedirá permiso para
cada commit. Al terminar, revisar:

- que el commit «Tester: fase roja» existe y que en él todos los tests fallaban por una aserción;
- cuántas vueltas de QA hubo y qué corrigió cada una;
- el último veredicto del QA:
  - **OK** u **OK con warnings revisados:** pasar al paso 6;
  - si la cadena paró antes, o tras la vuelta 3 sigue en KO: paso 5.

### 5. Decisiones del humano (solo si la cadena paró)

La cadena para y te devuelve el control en estos casos:

- **Dudas del tester:** volver al paso 2 con el arquitecto y después relanzar la cadena desde el
  tester.
- **Hallazgos del QA con destino `arquitecto` o `humano`:** la spec solo cambia con revisión humana.
  Decidir, lanzar al arquitecto si hace falta y después relanzar la cadena desde la fase afectada.
- **Una fase que no termina bien** (por ejemplo, el desarrollador no llega al 100 % en verde o ve un
  conflicto con un test): decidir quién corrige.
- **KO tras la vuelta 3:** el bucle no sigue; decidir cómo continuar.

### 6. Verificación final y entrega (humano)

1. Comprobar por cuenta propia, sin fiarse de los informes:

   ```powershell
   uv run --no-sync python -m pytest -q
   uv run --no-sync python -m mypy app
   uv run --no-sync ruff check .
   uv run --no-sync ruff format --check .
   git status                  # los tests no deben haber creado app/db/empleados.json
   uv run --no-sync fastapi dev
   ```

   Y probar la API en http://127.0.0.1:8000/docs: alta, listado con filtros, detalle, 404,
   baja lógica y contratos con `vencidos=true`. Además, lo que fijan las decisiones 1, 3, 6 y 14:
   reactivar a un empleado dado de baja con un `PUT` con `"activo": true`, repetir un alta con
   el mismo email (409), registrar un contrato `temporal` sin `fecha_fin` (422), y registrar un
   contrato con `"tipo": "prácticas"` (201) y otro con `practicas` sin tilde (422).
2. Rellenar el **registro de ejecución** (sección 5).
3. Generar `requirements.txt`. Incluye las dependencias de desarrollo, para poder ejecutar los tests
   con pip:

   ```powershell
   uv export --format requirements-txt --no-hashes --no-emit-project -o requirements.txt
   ```

4. Si el código está en un repositorio público, poner el enlace en `README.md`.
5. Commit: «Entrega».
6. Generar el zip. `git archive` solo incluye lo versionado: deja fuera `.venv`, `__pycache__` y
   las cachés, como pide el enunciado.

   ```powershell
   git archive --format=zip --prefix=directorio-empleados-contratos-fastapi/ -o ..\actmod2_josemanuel_velasco.zip HEAD
   ```

7. Subir el zip en la tarea de la Actividad 1 del aula y, en el texto de la entrega, resumir el
   sistema de agentes y remitir a este fichero.

## 5. Registro de ejecución

El zip no incluye el historial de git; esta tabla deja constancia de lo que dio cada fase, incluida
la fase roja. Los informes completos del QA están en `docs/qa/`.

| Paso | Fecha | Resultado | Commit |
|---|---|---|---|
| 0. Preparación y decisiones previas | 07/12/2026 | Arnés de agentes, configuración y 34 decisiones funcionales en `docs/enunciado.md` | Inicio |
| 1. Arquitecto v1 | 07/12/2026 | 61 criterios de aceptación, 13 tareas; 34 decisiones previas aplicadas; 16 dudas nuevas (N-01 a N-16) con suposición; hoy() añadida al esqueleto de app/storage.py (N-05) | Arquitecto v1 |
| 2. Arquitecto v2 | 07/12/2026 | N-01 a N-16 resueltas: 13 confirmadas (N-12, con el README documentando que la API es para un solo proceso), 2 corregidas (N-10: un fichero que rompe los invariantes de la API cuenta como corrupto; N-11: las lecturas también toman el cerrojo y devuelven copias, con CERROJO en el esqueleto) y 1 completada (N-14: bytes a texto en el 422; cuerpo no UTF-8 como text/plain, 422, y como JSON, 400). 65 criterios de aceptación, 13 tareas; 2 dudas nuevas (N-17 y N-18) | Arquitecto v2 |
| 2b. Arquitecto v3 | 07/12/2026 | N-17 y N-18 resueltas: 1 confirmada (N-17: cargar() y guardar() no toman el cerrojo) y 1 corregida (N-18: un contrato guardado que incumple las reglas de fecha_fin hace que el fichero sea corrupto; casos añadidos a CA-62). 65 criterios de aceptación, 13 tareas; 1 duda nueva (N-19) | Arquitecto v3 |
| 2c. Arquitecto v4 | 07/12/2026 | N-19 y N-20 resueltas, las dos confirmadas (N-19: al cargar, las claves desconocidas se ignoran y las que faltan toman su valor por defecto; N-20: Empleado no tiene valor por defecto para activo, así que un empleado guardado sin activo hace que el fichero sea corrupto, caso añadido a CA-62). 65 criterios de aceptación, 13 tareas; sin dudas abiertas | Arquitecto v4 |
| 3. Entorno | 07/12/2026 | Python 3.13.18 (uv python pin 3.13); uv sync: 69 paquetes instalados (72 resueltos en uv.lock, contando el propio proyecto); uv.lock generado | Humano: entorno |
| 4a. Cadena: tester | 07/12/2026 | 170 tests: 170 failed, 0 passed, 0 errores (156 AssertionError y 14 DID NOT RAISE RuntimeError); existen las 4 pruebas de la rúbrica. Después se vio que el test de CA-32 no fallaba por una aserción, sino por un TypeError del propio test (corregido en el paso 5) | Tester: fase roja |
| 4b. Cadena: desarrollador | 07/12/2026 | 1.er intento: 168 passed y 2 failed por errores de los propios tests (CA-32: llamada errónea al helper; CA-61: monkeypatch.undo() deshacía también RUTA_DATOS), y la cadena paró. Tras corregir los tests: 170 passed en 3 ejecuciones; mypy y Ruff sin errores; sin app/db/ | Tester: corrección CA-32 y CA-61; Desarrollador: verde |
| 4c. Cadena: QA vuelta 1 | 07/12/2026 | KO: 1 KO (faltaba -> None en FalloDeDisco.__init__ de los tests, destino tester) y 8 WARNING | QA vuelta 1 |
| 4d. Bucle automático | 07/12/2026 | Vuelta 1: el tester añade -> None; no hizo falta el desarrollador → QA vuelta 2: OK con warnings (0 KO, 8 WARNING). Vuelta 3, decidida por el humano: el tester comprueba la ruta del fichero en el mensaje del RuntimeError (CA-57 y CA-62) y pasa a un test aparte el caso NaN de CA-54 → QA vuelta 3: OK (0 KO, 0 WARNING nuevos) | Tester: corrección vuelta 2; QA vuelta 2; Tester: corrección vuelta 3; QA vuelta 3 |
| 5. Decisiones del humano | 07/12/2026 | La cadena paró en el desarrollador por dos tests erróneos (CA-32 y CA-61): son errores de los tests, los corrige el tester y la cadena continúa. De los 8 WARNING de la vuelta 2, 2 se corrigen (vuelta 3) y 6 se aceptan: tests sin docstring, tabla «Carpetas» de AGENTS.md, cargar() en el lifespan, «v3» en docs/tareas.md, vuelta atrás duplicada y pruebas obligatorias parametrizadas | — |
| 6. Verificación final | 07/12/2026 | 170 passed; mypy y Ruff sin errores (28 ficheros con formato correcto); los tests no crean app/db/. Prueba automática contra el servidor real (uvicorn y httpx, sin TestClient): 38 de 38 comprobaciones OK, incluidas 20 altas concurrentes sin ids repetidos, 10 altas simultáneas con el mismo email (1 × 201 y 9 × 409), 10 contratos concurrentes y la recarga de los datos al reiniciar. Prueba en /docs (Swagger UI) hecha por Claude con un navegador automatizado (Playwright) sobre fastapi dev, a petición del humano: 18 de 18 comprobaciones OK: alta, listado con filtros de cargo y activo, detalle, 404, baja lógica, contratos con vencidos=true y false, y las decisiones 1 (temporal sin fecha_fin → 422), 3 (email repetido con otras mayúsculas → 409), 6 (PUT con "activo": true reactiva) y 14 ("prácticas" → 201 y "practicas" → 422). requirements.txt generado con uv export | Entrega |
