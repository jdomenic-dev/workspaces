# Bitácora de correcciones

Registro, en el orden en que se hicieron, de cada issue de `issues-identificados.md` que se corrigió. Cada corrección es un commit con su test de regresión: primero se escribe el test y se comprueba que **falla** (rojo), luego se corrige y se comprueba que **pasa** (verde).

## Orden de trabajo

| Orden | Issue | Severidad | Título | Commit | Estado |
| --- | --- | --- | --- | --- | --- |
| 1 | ISS-09 | Medio | Los tests comparten una misma base de datos | `test: isolate database per test` | Corregido |
| 2 | ISS-01 | Crítico | Un cliente ve espacios a los que no fue invitado | `fix(espacios): list only the spaces a client was invited to` | Corregido |
| 3 | ISS-16 | Bajo | El comando de pruebas del README no funciona | `fix(tests): add pythonpath so plain pytest works` | Corregido |
| 4 | ISS-02 | Crítico | El HTML del reporte se entrega sin autenticar ni autorizar | `fix(reportes): require authorization to read a report` | Corregido |
| 5 | ISS-03 | Alto | La métrica de espacios abiertos cuenta también los cerrados | `fix(workspace): count only open spaces in the metric` | Corregido |
| 6 | ISS-07 | Medio | Los tests existentes no detectan los defectos de las reglas | `fix(workspace): count only open spaces in the metric` | Corregido |
| 7 | ISS-04 | Alto | Se puede abrir un espacio con un reporte de otro workspace o inexistente | `fix(espacios): reject reports that do not belong to the workspace` | Corregido |
| 8 | ISS-05 | Medio | Los invitados no se validan al abrir un espacio | `fix(espacios): validate invitees when opening a space` | Corregido |
| 9 | ISS-06 | Medio | Los espacios cerrados se ordenan por fecha de creación | `fix(espacios): sort closed spaces by close date and trim names` | Corregido |
| 10 | ISS-10 | Bajo | Un nombre de espacio con solo espacios se guarda vacío | `fix(espacios): sort closed spaces by close date and trim names` | Corregido |
| 11 | ISS-08 | Medio | El front queda en "Cargando..." infinito si falla la carga del workspace | `fix(frontend): show workspace load errors, fix typo and encode space id` | Corregido |
| 12 | ISS-11 | Bajo | Error de ortografía en el formulario de nuevo espacio | `fix(frontend): show workspace load errors, fix typo and encode space id` | Corregido |
| 13 | ISS-13 | Bajo | Los ids no se codifican en las URLs del cliente HTTP | `fix(frontend): show workspace load errors, fix typo and encode space id` | Corregido |
| 14 | ISS-12 | Bajo | El reporte embebido no usa sandbox ni política de seguridad | `fix(frontend): sandbox the embedded report iframe` | Corregido |
| 15 | ISS-15 | Bajo | El `.venv` y las cachés se incluyeron en el paquete recibido | `docs(readme): warn about a venv copied from another machine` | Corregido (documentación) |
| 16 | ISS-14 | Bajo | Las imágenes Docker no son reproducibles ni mínimas | `fix(docker): slim images, install with the lockfile and split dev dependencies` | Corregido |

El orden no es estrictamente por severidad. ISS-09 va primero porque es **prerrequisito** de los demás tests de regresión: varios comparan listas exactas y un test que escribe en la base compartida los volvería dependientes del orden de ejecución.

---

## ISS-09: base de datos aislada por test

**Qué estaba mal.** `conftest.py` creaba una sola base temporal al importar el módulo y todos los tests la compartían. Cualquier test que escribiera (por ejemplo, abrir un espacio) cambiaba el resultado de los tests siguientes.

**Rojo.** Se agregó `tests/test_aislamiento_bd.py` con dos tests ordenados a propósito: el primero abre un espacio y el segundo comprueba que Laura sigue viendo solo sus 4 espacios sembrados. Resultado antes del arreglo: `2 failed, 13 passed`. El segundo falló y además **rompió un test que ya existía** (`test_dueno_lista_sus_abiertos`), porque vio el espacio creado por el primero.

**Qué se cambió.** La fixture `client` ahora recibe `tmp_path` y usa `monkeypatch` para apuntar `app.db.DATABASE_PATH` a un archivo nuevo en cada test. Al iniciar el `TestClient`, la app crea el esquema y carga los datos de ejemplo en esa base. Se conservó la base temporal global solo como red de seguridad para que nada abra `data/app.db` al importar.

**Verde.** `15 passed` con el orden normal y también con los archivos en orden inverso (`test_workspace`, `test_espacios`, `test_aislamiento_bd`), lo que demuestra que ya no hay dependencia de orden. La base de desarrollo `backend/data/app.db` no se toca.

**Archivos.** `backend/tests/conftest.py`, `backend/tests/test_aislamiento_bd.py`.

---

## ISS-01: un cliente solo ve los espacios donde fue invitado

**Qué estaba mal.** En `_espacios_visibles` (`backend/app/routers/espacios.py`), la rama del cliente hacía `JOIN espacio_invitados` pero nunca filtraba por el usuario en sesión. Todos los clientes recibían todos los espacios que tuvieran al menos un invitado, incluso de otro workspace.

**Rojo.** Se escribió `test_cliente_solo_lista_espacios_donde_esta_invitado` (5 casos: `u-marta`, `u-sofia`, `u-carlos`, `u-elena`, `u-ruben`). Antes del arreglo: `5 failed`.

**Qué se cambió.** La consulta ahora filtra `WHERE ei.usuario_id = ? AND e.estatus = ?` y recibe el id del usuario en sesión. Son 2 líneas.

**Verde.** `20 passed`. Prueba manual con `u-ruben`: antes recibía 6 espacios (dos de Grupo Modelo); ahora recibe `[]`. `u-sofia`, cliente de dos dueños, sigue viendo los espacios de ambos.

**Archivos.** `backend/app/routers/espacios.py`, `backend/tests/test_espacios.py`.

---

## ISS-16: `pytest` a secas funciona desde `backend/`

**Qué estaba mal.** El README indica `cd backend` y `pytest`, pero fallaba con `ModuleNotFoundError: No module named 'app'`. `pytest` no agrega `backend/` al path de importación; solo `python -m pytest` lo hacía.

**Rojo.** Correr `pytest` desde `backend/` con el `pytest.ini` original. Falla en `tests/conftest.py`, también con el `conftest.py` original.

**Qué se cambió.** Se agregó `pythonpath = .` a `backend/pytest.ini`. Una línea.

**Verde.** `pytest` a secas desde `backend/`: `20 passed`. `python -m pytest` y el comando desde la raíz del repo siguen funcionando.

**Archivos.** `backend/pytest.ini`. No lleva test propio: el único test posible sería correr `pytest` dentro de `pytest`.

---

## ISS-02: el HTML del reporte exige autenticación y autorización

**Qué estaba mal.** `GET /api/reportes/{id}/html` recibía `usuario_id` por la URL y nunca lo usaba. No pedía el header `X-User-Id`, así que cualquiera descargaba cualquier reporte, de cualquier workspace.

**Rojo.** Se escribió `backend/tests/test_reportes.py` (casos de 401, 404, 403 y 200). Antes del arreglo, 10 de los 11 tests nuevos fallaban y el endpoint respondía `422` por el parámetro obligatorio.

**Qué se cambió.**
- Backend: el endpoint usa `usuario_actual` (header `X-User-Id`). Orden `401`, `404`, `403`. Lo ve el dueño del workspace del reporte, o un cliente invitado a al menos un espacio (abierto o cerrado) que use ese reporte. Se quita el parámetro `usuario_id`.
- Frontend: `api.reporteHtml` pide el HTML con `fetch` y el header, y `Espacio.tsx` lo muestra con `<iframe srcDoc>`, con estados "Cargando reporte..." y error. Criterio documentado en `docs/decisiones_abiertas.md` (D1 y D2).

**Verde.** `32 passed`. `npm run typecheck` sin errores. Prueba con la API en marcha: sin header `401`; `u-ruben` (sin invitaciones) `403`; `u-marta` en `rep-001` `200`; `u-marta` en `rep-002` `403`; `u-laura` (dueña) `200`; `u-diego` (otro dueño) `403`; reporte inexistente `404`. Una verificación independiente confirmó que quitar el chequeo de acceso hace fallar 3 tests.

**Archivos.** `backend/app/routers/reportes.py`, `backend/tests/test_reportes.py`, `frontend/src/api.ts`, `frontend/src/pages/Espacio.tsx`.

---

## ISS-03: la métrica cuenta solo los espacios abiertos

**Qué estaba mal.** `GET /api/workspace` calculaba `espacios_abiertos` con `COUNT(*)` sobre todos los espacios del workspace, sin filtrar por estatus. Pepsi mostraba 7 y debía mostrar 4.

**Rojo.** Con el `assert` de ISS-07 ya escrito, `test_metrica_espacios_abiertos` falla (`7 == 4`) y el test nuevo para Grupo Modelo también (`3 == 2`).

**Qué se cambió.** La consulta ahora lleva `AND estatus = 'abierto'`. Una línea en `backend/app/routers/workspace.py`.

**Verde.** `33 passed`. Con la API en marcha, `u-laura` pasa de `espacios_abiertos: 7` a `4`.

**Archivos.** `backend/app/routers/workspace.py`, `backend/tests/test_workspace.py`.

## ISS-07: el test de la métrica ahora sí comprueba algo

**Qué estaba mal.** `test_metrica_espacios_abiertos` terminaba con `datos["espacios_abiertos"]` sin `assert`, así que nunca podía fallar y escondía ISS-03.

**Qué se cambió.** Se completó con `assert datos["espacios_abiertos"] == 4` y se agregó un test para otro workspace (`u-diego`, esperado `2`), para que el valor no pueda estar fijo en el código.

**Cierre.** La segunda parte del issue ("un test de regresión por cada issue funcional") se cumplió a medida que se corrigió cada uno. Mapa de issue a test:

| Issue | Test de regresión |
| --- | --- |
| ISS-01 | `test_cliente_solo_lista_espacios_donde_esta_invitado` (5 clientes), `test_espacios.py` |
| ISS-02 | `test_reportes.py` (12 casos de 401, 404, 403 y 200) |
| ISS-03 | `test_metrica_espacios_abiertos` y `test_metrica_cuenta_solo_los_abiertos_de_su_workspace`, `test_workspace.py` |
| ISS-04 | `test_abrir_espacio_con_reporte_ajeno_o_inexistente_regresa_422`, `test_espacios.py` |
| ISS-05 | `test_abrir_espacio_valida_invitados` (5 casos), `test_espacios.py` |
| ISS-06 | `test_cerrados_se_ordenan_por_fecha_de_cierre`, `test_espacios.py` |
| ISS-09 | `test_aislamiento_bd.py` |
| ISS-10 | `test_nombre_de_solo_espacios_regresa_422`, `test_espacios.py` |

**Sin test automatizado, y por qué.** ISS-16 (el comando `pytest` del README: el único test posible sería correr `pytest` dentro de `pytest`), ISS-08, ISS-11, ISS-12 e ISS-13 (frontend: el proyecto no trae runner de pruebas de front; se verificaron con `typecheck`, `build` y prueba en navegador), ISS-14 (Docker) e ISS-15 (documentación).

**Archivos.** `backend/tests/test_workspace.py`.

---

## ISS-04: el reporte de un espacio nuevo debe ser del workspace del dueño

**Qué estaba mal.** `POST /api/espacios` insertaba el `reporte_id` sin validarlo. Los docs exigen `422` si el reporte no pertenece al workspace del dueño. Con `NO-EXISTE` o con el reporte de otro workspace respondía `201`.

**Rojo.** `test_abrir_espacio_con_reporte_ajeno_o_inexistente_regresa_422` (casos `rep-004`, de Grupo Modelo, y `NO-EXISTE`). Antes del arreglo: `2 failed` con `201 == 422`. El test comprueba además que la lista de abiertos no cambia (no se crea nada).

**Qué se cambió.** Antes de insertar, se consulta `reportes WHERE id = ? AND workspace_id = ?`; si no hay fila, `422` con "El reporte no existe o no pertenece a tu workspace". Cinco líneas en `crear_espacio`.

**Verde.** `35 passed`. El test existente `test_dueno_abre_espacio` (reporte propio) sigue pasando. Con la API en marcha, `rep-004` y `NO-EXISTE` responden `422`.

**Archivos.** `backend/app/routers/espacios.py`, `backend/tests/test_espacios.py`.

---

## ISS-05: los invitados se validan al abrir un espacio

**Qué estaba mal.** `POST /api/espacios` insertaba cualquier id de `invitados` con `INSERT OR IGNORE`. Los docs piden `404` si un invitado no existe y `422` si no es de tipo `cliente`, sin crear nada. Se guardaban ids inexistentes y se podía invitar a un dueño o al propio dueño.

**Rojo.** `test_abrir_espacio_valida_invitados` (5 casos: inexistente, cliente válido más inexistente, dueño de otro workspace, el propio dueño, e inexistente más dueño). Antes del arreglo: `5 failed`. Cada caso comprueba además que la lista de abiertos no cambia.

**Qué se cambió.** Antes de crear el espacio se consultan los tipos de todos los ids invitados en una sola consulta. Si falta alguno, `404`; si alguno no es `cliente`, `422`. El `404` va antes que el `422` (criterio D3 de `docs/decisiones_abiertas.md`). Los ids repetidos en la lista se tratan como uno.

**Verde.** `40 passed`. Un sondeo con base temporal confirma los mensajes: `404 Usuario invitado no encontrado: fantasma` y `422 Solo se puede invitar a usuarios de tipo cliente`, y que una lista válida (incluso con un id repetido) sigue respondiendo `201`.

**Archivos.** `backend/app/routers/espacios.py`, `backend/tests/test_espacios.py`.

---

## ISS-06: los espacios cerrados se ordenan por fecha de cierre

**Qué estaba mal.** `_espacios_visibles` ordenaba siempre por `creado_en`. Los docs piden que la lista de cerrados vaya por `cerrado_en`, el más reciente primero. Para Pepsi el orden era `esp-006, 005, 007` y debía ser `esp-007, 005, 006`.

**Rojo.** `test_cerrados_se_ordenan_por_fecha_de_cierre` falla (`esp-006 != esp-007`). Se agregó también `test_abiertos_siguen_ordenados_por_fecha_de_creacion`, que ya pasaba y protege el comportamiento previo.

**Qué se cambió.** Se elige la columna de orden según el estatus que se lista (`cerrado_en` para cerrados, `creado_en` para abiertos) y se usa en las dos ramas (dueño y cliente). La columna sale de un valor fijo, no del usuario.

**Verde.** `44 passed`. La rama del cliente comparte el mismo cambio, pero el seed no tiene ningún cliente con dos cerrados, así que solo la rama del dueño tiene un test directo.

**Archivos.** `backend/app/routers/espacios.py`, `backend/tests/test_espacios.py`.

## ISS-10: un nombre de solo espacios es inválido

**Qué estaba mal.** `Field(min_length=1)` validaba antes del `.strip()`. Un nombre `"   "` pasaba la validación, respondía `201` y se guardaba como cadena vacía. Los docs exigen entre 1 y 80 caracteres.

**Rojo.** `test_nombre_de_solo_espacios_regresa_422` falla (`201 == 422`). Se agregó `test_nombre_se_guarda_sin_espacios_en_los_extremos`, que ya pasaba (`"  Sabritas Q4  "` se guarda como `"Sabritas Q4"`).

**Qué se cambió.** Un validador de Pydantic recorta el nombre antes de aplicar `min_length` y `max_length`. Cuatro líneas en el modelo `NuevoEspacio`.

**Verde.** `44 passed`.

**Archivos.** `backend/app/routers/espacios.py`, `backend/tests/test_espacios.py`.

---

## ISS-08: el workspace muestra el error en vez de quedarse cargando

**Qué estaba mal.** En `Workspace.tsx`, el `Promise.all(...).then(...)` no tenía `.catch`. Si un cliente abría `/workspace`, el servidor respondía `403` y la pantalla se quedaba en "Cargando tu workspace..." para siempre. La especificación pide no dejar nunca un "Cargando..." infinito.

**Qué se cambió.** Se agregó un estado `error`, un `.catch` que guarda el mensaje del servidor y un `.finally` que apaga `cargando` en ambos casos. Si hay error, se muestra con la clase `.error`. Es el mismo patrón que ya usa `MisEspacios.tsx`.

**Verificación.** El front no tiene runner de pruebas, así que se comprobó con `npm run typecheck` (sin errores), `vite build` (compila) y prueba manual en la UI: un cliente que abre `/workspace` ve "Solo el dueño puede ver el workspace" en lugar de "Cargando...".

**Archivos.** `frontend/src/pages/Workspace.tsx`.

## ISS-11: ortografía del formulario

**Qué estaba mal.** El título del formulario decía "Abrir nuevo epacio".

**Qué se cambió.** Ahora dice "Abrir nuevo espacio". **Archivos.** `frontend/src/components/NuevoEspacio.tsx`.

## ISS-13: el id del espacio se codifica en la URL

**Qué estaba mal.** `api.espacio` interpolaba el id sin `encodeURIComponent`; un id con `/`, `?` o `#` rompería la ruta. (La otra función citada en el issue, la del HTML del reporte, ya se corrigió con ISS-02.)

**Qué se cambió.** El id pasa por `encodeURIComponent`. **Archivos.** `frontend/src/api.ts`.

---

## ISS-12: el reporte embebido corre en un `iframe` con `sandbox`

**Qué estaba mal.** El `iframe` que muestra el reporte no tenía restricciones: cualquier `<script>` dentro de un reporte se ejecutaría con el mismo origen que la aplicación y podría leer o falsificar la sesión guardada en `localStorage`. Hoy los 5 reportes son HTML estático sin scripts, así que era un riesgo latente.

**Qué se cambió.** Se agregó `sandbox=""` al `iframe` de `Espacio.tsx`. Un `sandbox` vacío aplica todas las restricciones: no se ejecutan scripts, no hay formularios y el documento queda en un origen aislado, sin acceso a `localStorage` ni a la sesión.

**Sobre la cabecera CSP del issue.** El issue proponía además una cabecera `Content-Security-Policy` en la respuesta del reporte. Desde ISS-02 el reporte se pide con `fetch` y se muestra con `srcDoc`; un documento `srcdoc` hereda la política del documento que lo contiene y **no** aplica las cabeceras de la respuesta original, así que esa cabecera no tendría efecto. La protección efectiva es el `sandbox`, y por eso no se agregó la cabecera.

**Verificación.** `npm run typecheck` sin errores. En un Chrome real, con `u-marta` en el espacio `esp-001`: el `iframe` tiene `sandbox=""`; un script inyectado en el reporte **no se ejecuta** con el `sandbox` y **sí se ejecuta** al quitar el atributo (misma página, misma prueba). El reporte se sigue viendo completo y con sus estilos, porque los reportes solo usan CSS en línea.

**Archivos.** `frontend/src/pages/Espacio.tsx`.

---

## ISS-15: el `.venv` de otra máquina no debe confundir al clonar

**Qué estaba mal.** El paquete recibido traía `backend/.venv/` creado en otra máquina (`C:\Users\AnaDatswhy\...`). Ese entorno no se puede ejecutar y confunde a quien lo usa tal cual.

**Qué se verificó.** No es un defecto de código y no entró al repositorio: `git ls-files` no lista ningún archivo de `.venv` (0 resultados) y `.gitignore` lo excluye (`.gitignore:3: .venv/`). Cualquiera que clone el repo recibe una carpeta limpia.

**Qué se cambió.** El README, en la opción local, ahora indica borrar un `backend/.venv` que no funcione (por ejemplo, copiado de otra máquina) antes de crear el propio.

**Sin test ni captura de la app.** La evidencia es el resultado de `git ls-files` filtrando `.venv` (vacío) y de `git check-ignore -v backend/.venv`.

**Archivos.** `README.md`.

---

## ISS-14: imágenes Docker mínimas y reproducibles

**Qué estaba mal.** (a) Sin `.dockerignore`, `COPY . .` metía en la imagen del backend el `.venv` local y la carpeta `data/` con la base de desarrollo. (b) La imagen del front copiaba solo `package.json` y corría `npm install`, ignorando `package-lock.json`. (c) `pytest` y `httpx` estaban en `requirements.txt`, así que viajaban en la imagen de ejecución.

**Medición antes y después** (imágenes construidas con las etiquetas `iss14-*`, ya eliminadas):

| Medida | Antes | Después |
| --- | --- | --- |
| Contenido de `/app` en el backend | 44 MB, con `.venv` (44 MB) y `data/` | 436 KB, sin `.venv` ni `data/` |
| `pytest` y `httpx` en la imagen del backend | instalados | no están |
| Imagen del backend | 314 MB | 247 MB |
| Imagen del front | 600 MB | 330 MB |
| Instalación del front | `npm install`, 70 paquetes, 81 s | `npm ci`, 71 paquetes, 5 s |

La imagen nueva del backend arranca: `GET /api/health` responde `{"ok":true}` y la base propia del contenedor trae los 7 usuarios del seed, no los datos locales.

**Qué se cambió.**
- `backend/.dockerignore` (`.venv/`, `data/`, cachés) y `frontend/.dockerignore` (`node_modules/`, `dist/`).
- `frontend/Dockerfile` copia `package.json` y `package-lock.json` y usa `npm ci`, con las versiones exactas del lockfile.
- `backend/requirements.txt` queda solo con las dependencias de ejecución. `backend/requirements-dev.txt` las incluye (`-r requirements.txt`) y agrega `pytest` y `httpx`. El README manda instalar `requirements-dev.txt` para correr el proyecto y las pruebas en local; el `Dockerfile` sigue usando `requirements.txt`.

**Verificación.** `docker compose config` sigue siendo válido y `pip install --dry-run -r requirements-dev.txt` resuelve bien. La diferencia de 81 s a 5 s no es una comparación pura (cambió también la caché de capas), pero `npm ci` evita resolver versiones.

**Archivos.** `backend/.dockerignore`, `frontend/.dockerignore`, `frontend/Dockerfile`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `README.md`.
