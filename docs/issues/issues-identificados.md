# Registro de issues

Hallazgos de la revisión del código existente contra `docs/reglas_negocio.md` (fuente de verdad) y `docs/especificacion_ui.md`. Este archivo es la base del Excel de entrega.

Cómo leerlo: cada issue tiene un ID estable (`ISS-xx`) que se usará en el mensaje del commit que lo corrige y en los tests de regresión.

## Escala de severidad

| Severidad | Criterio |
| --- | --- |
| Crítico | Expone información a quien no debe verla o rompe la regla central de los docs. |
| Alto | Una función principal da un resultado incorrecto, o falta una validación de dominio que los docs exigen. |
| Medio | Comportamiento incorrecto acotado, o una falla que esconde otros defectos. |
| Bajo | Calidad, robustez o detalle cosmético sin impacto funcional directo. |

## Resumen

| Severidad | Cantidad |
| --- | --- |
| Crítico | 2 |
| Alto | 2 |
| Medio | 5 |
| Bajo | 7 |
| **Total** | **16** |

## Issues

Orden de corrección: de arriba hacia abajo, de Crítico a Bajo. Excepción registrada: ISS-09 se corrigió primero porque los tests de regresión de los demás issues dependen de que cada test tenga su propia base de datos.

| ID | Issue | Categoría | Severidad | Dónde está | Descripción | Cómo se arregla | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ISS-01 | Un cliente ve espacios a los que no fue invitado | Seguridad / Control de acceso | Crítico | `backend/app/routers/espacios.py:44-52` (`_espacios_visibles`, rama cliente) | La consulta hace `JOIN espacio_invitados` pero nunca filtra por el usuario en sesión. Cualquier cliente recibe todos los espacios que tengan al menos un invitado, incluso de otro workspace. Evidencia: `u-ruben` (sin invitaciones propias) lista `esp-001, 002, 003, 004, 008, 009`; `esp-008` y `esp-009` son de Grupo Modelo. Viola la regla central: un cliente nunca ve un espacio al que no fue invitado. | Agregar `AND ei.usuario_id = ?` con el id del usuario en sesión. Test de regresión: cada cliente solo recibe sus espacios. | Corregido (ver issues-fixes.md) |
| ISS-02 | El HTML del reporte se entrega sin autenticar ni autorizar | Seguridad / Control de acceso | Crítico | `backend/app/routers/reportes.py:28-45` (`ver_reporte_html`) y `frontend/src/api.ts:38-39` | El endpoint recibe `usuario_id` por query string y nunca lo usa. No exige `X-User-Id`. Evidencia: `GET /api/reportes/rep-001/html?usuario_id=nadie` responde `200` sin header. Cualquiera descarga cualquier reporte, de cualquier workspace. Los docs: el cliente ve un reporte solo si está invitado a un espacio que lo use. | Exigir `usuario_actual`. Permitir al dueño del workspace del reporte, o al cliente invitado a un espacio abierto o cerrado que use ese reporte; `403` en otro caso. En el front, pedirlo con `fetch` y el header y mostrarlo con `srcdoc` (ver `docs/decisiones_abiertas.md`). | Corregido (ver issues-fixes.md) |
| ISS-03 | La métrica de espacios abiertos cuenta también los cerrados | Funcional | Alto | `backend/app/routers/workspace.py:18-21` | `SELECT COUNT(*) FROM espacios WHERE workspace_id = ?` no filtra `estatus = 'abierto'`. Evidencia: `u-laura` recibe `espacios_abiertos = 7`; el valor correcto es 4 (`esp-001` a `esp-004`). La métrica principal del workspace es incorrecta. | Agregar `AND estatus = 'abierto'`. Test de regresión con el valor exacto (4) y que cerrar un espacio lo descuente. | Corregido (ver issues-fixes.md) |
| ISS-04 | Se puede abrir un espacio con un reporte de otro workspace o inexistente | Validación / Seguridad | Alto | `backend/app/routers/espacios.py:83-104` (`crear_espacio`, inserción en :92-96) | No se valida `reporte_id`. Los docs exigen `422` si el reporte no pertenece al workspace del dueño. Evidencia: `reporte_id = "NO-EXISTE"` responde `201`. Un dueño puede adjuntar el reporte de otro workspace, y junto con ISS-02 leerlo. | Antes de insertar, verificar que el reporte exista y pertenezca a `ws["id"]`; si no, `422`. Test de regresión: reporte ajeno e inexistente. | Corregido (ver issues-fixes.md) |
| ISS-05 | Los invitados no se validan al abrir un espacio | Validación / Integridad | Medio | `backend/app/routers/espacios.py:97-101`; `backend/app/db.py:14` | Los docs piden `404` si un invitado no existe y `422` si no es de tipo `cliente`, sin crear nada. El código inserta cualquier id con `INSERT OR IGNORE`. SQLite no valida llaves foráneas porque falta `PRAGMA foreign_keys`. Evidencia: `invitados = ["fantasma", "u-laura"]` responde `201`; se guarda el id inexistente y la dueña se invita a sí misma. | Validar todos los ids antes de insertar: inexistente `404`, no cliente `422`, y no crear el espacio si alguno falla (una sola transacción). Opcional: activar `PRAGMA foreign_keys = ON` como defensa adicional. | Corregido (ver issues-fixes.md) |
| ISS-06 | Los espacios cerrados se ordenan por fecha de creación | Funcional | Medio | `backend/app/routers/espacios.py:40` y `:49` | Los docs piden la lista de cerrados por `cerrado_en` descendente. Ambas ramas ordenan por `creado_en`. Evidencia: orden actual `esp-006, 005, 007`; el correcto es `esp-007` (15-may), `esp-005` (30-abr), `esp-006` (10-abr). | Ordenar por `cerrado_en DESC` cuando el estatus sea `cerrado`, y por `creado_en DESC` cuando sea `abierto`. Test de regresión con el orden exacto. | Corregido (ver issues-fixes.md) |
| ISS-07 | Los tests existentes no detectan los defectos de las reglas | Calidad de pruebas | Medio | `backend/tests/test_workspace.py:22-26` y `backend/tests/` | `test_metrica_espacios_abiertos` termina con `datos["espacios_abiertos"]` sin `assert`, así que nunca falla y esconde ISS-03. No hay pruebas de aislamiento entre clientes, de reportes ni de validaciones al abrir un espacio. 13 tests pasan en verde con todos los defectos presentes. | Completar el `assert` con el valor esperado y agregar un test de regresión por cada issue funcional de este documento. | Corregido (ver issues-fixes.md) |
| ISS-08 | El front queda en "Cargando..." infinito si falla la carga del workspace | Frontend / Manejo de errores | Medio | `frontend/src/pages/Workspace.tsx:20-29` | `Promise.all(...).then(...)` no tiene `.catch`. Si un cliente abre `/workspace`, el back responde `403` y la pantalla nunca sale de "Cargando tu workspace...". La especificación pide nunca dejar una pantalla en blanco ni un "Cargando..." infinito. | Agregar `.catch` que guarde el mensaje del servidor y lo muestre con `.error`, y apagar `cargando` en ambos casos. | Corregido (ver issues-fixes.md) |
| ISS-09 | Los tests comparten una misma base de datos entre sí | Calidad de pruebas | Medio | `backend/tests/conftest.py:8-9` y `backend/tests/test_espacios.py:23-36` | La base de pruebas se crea una vez por sesión. `test_dueno_abre_espacio` inserta un espacio que los tests posteriores ven, así que los resultados dependen del orden de ejecución. Un test que cuente abiertos o cierre un espacio contaminaría a los demás. | Crear una base nueva y sembrada por cada test (fixture con ruta temporal por test). | Corregido (ver issues-fixes.md) |
| ISS-10 | Un nombre de espacio con solo espacios se guarda vacío | Validación | Bajo | `backend/app/routers/espacios.py:77` y `:95` | `Field(min_length=1)` valida antes de `.strip()`. Evidencia: `nombre = "   "` responde `201` y guarda `""`. Los docs exigen entre 1 y 80 caracteres. | Recortar antes de validar (validador `strip` en el modelo) y responder `422` si queda vacío. | Corregido (ver issues-fixes.md) |
| ISS-11 | Error de ortografía en el formulario de nuevo espacio | Frontend / UI | Bajo | `frontend/src/components/NuevoEspacio.tsx:54` | El título dice "Abrir nuevo epacio". | Cambiar a "Abrir nuevo espacio". | Corregido (ver issues-fixes.md) |
| ISS-12 | El reporte embebido no usa `sandbox` ni política de seguridad | Seguridad / Defensa en profundidad | Bajo | `frontend/src/pages/Espacio.tsx:66-69`; `backend/app/routers/reportes.py:44` | El `iframe` ejecuta el HTML del reporte con el origen de la app, con acceso a `localStorage` (donde está la sesión). Hoy los 5 reportes son estáticos y sin scripts, pero cualquier reporte futuro con `<script>` podría leer o falsificar la sesión. | Agregar `sandbox=""` al `iframe` (los reportes actuales no usan scripts) y la cabecera `Content-Security-Policy` en la respuesta. | Corregido (ver issues-fixes.md) |
| ISS-13 | Los ids no se codifican en las URLs del cliente HTTP | Frontend / Robustez | Bajo | `frontend/src/api.ts:34` y `:39` | `espacio(id)` y `urlReporteHtml(reporteId)` interpolan el id sin `encodeURIComponent`. Un id con `/`, `?` o `#` rompería la ruta. Hoy los ids son seguros (`esp-xxxxxxxx`). | Envolver los ids en `encodeURIComponent`. | Corregido (ver issues-fixes.md) |
| ISS-14 | Las imágenes Docker no son reproducibles ni mínimas | Infraestructura | Bajo | `backend/Dockerfile:5`; `frontend/Dockerfile:3-4`; `backend/requirements.txt` | (a) Sin `.dockerignore`, `COPY . .` mete `.venv` y `data/` en la imagen. (b) El front copia solo `package.json` y corre `npm install`, ignorando `package-lock.json`. (c) `pytest` y `httpx` están en las dependencias de ejecución. | (a) Agregar `.dockerignore` en `backend/` y `frontend/`. (b) Copiar `package*.json` y usar `npm ci`. (c) Separar `requirements-dev.txt`. | Corregido (ver issues-fixes.md) |
| ISS-15 | El `.venv` y las cachés se incluyeron en el paquete recibido | Entrega / Higiene del repo | Bajo | `backend/.venv/` y `backend/.pytest_cache/` (zip original) | El entorno virtual apunta a una máquina ajena (`C:\Users\AnaDatswhy\...`) y no ejecuta. No entró al repo gracias a `.gitignore`, pero induce a error al clonar. | Documentado: crear un entorno nuevo con `python -m venv`. No requiere cambio de código; el `README.md` ya lo indica. | Corregido (documentación; ver issues-fixes.md) |
| ISS-16 | El comando de pruebas del README no funciona | Documentación / Entorno | Bajo | `README.md` (sección "Pruebas") y `backend/pytest.ini` | Siguiendo el README (`cd backend` y `pytest`) falla con `ModuleNotFoundError: No module named 'app'` en `tests/conftest.py`: `pytest` a secas no agrega `backend/` al path de importación y solo `python -m pytest` funciona. Reproducido también con el `conftest.py` original del commit inicial. | Agregar `pythonpath = .` en `backend/pytest.ini`. Comprobar que `pytest` a secas ejecuta los tests desde `backend/`. | Corregido (ver issues-fixes.md) |

## Revisado y descartado (no son defectos)

| Tema | Conclusión |
| --- | --- |
| Inyección SQL | Todas las consultas usan parámetros. `estatus` está acotado con `Literal`. Sin hallazgo. |
| Recorrido de rutas en el reporte | `archivo` sale de la base de datos y `reporte_id` solo se usa como parámetro. Sin hallazgo hoy. |
| `404` para espacio inexistente y `403` para uno existente sin acceso | Es lo que piden los docs (sección "Detalle de un espacio"). Revela que el id existe, pero es el comportamiento especificado. |
| Autenticación con `X-User-Id` sin credenciales | Es una decisión declarada del proyecto (README, sección "Autenticación"). No se corrige. |
| `--reload` y volúmenes montados en Docker | Configuración de desarrollo intencional. |
| Contenido oculto o instrucciones dirigidas a una IA en reportes, código o docs | Revisados a fondo. No se encontró nada. |

## Funcionalidad por construir (no son issues)

Mensajes, cerrar espacio, invitar y quitar clientes, y la pantalla de espacio están descritos en `docs/reglas_negocio.md` y `docs/especificacion_ui.md`. Se registrarán como tareas aparte, no como defectos.
