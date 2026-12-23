# Cómo correr las pruebas

El proyecto tiene **149 pruebas automatizadas del backend** (pytest). El frontend no tiene un runner de pruebas: se verifica con el chequeo de tipos, la compilación y una revisión manual en el navegador (pasos más abajo).

## Backend (pytest)

Requiere Python 3.12 o superior. Desde la carpeta `backend`:

```bash
cd backend
python -m venv .venv                 # solo la primera vez
.venv\Scripts\activate               # Windows
source .venv/bin/activate            # macOS / Linux
pip install -r requirements-dev.txt  # incluye pytest y httpx
pytest
```

Se corre desde `backend/`. El resultado esperado es `149 passed`.

Cómo correr solo una parte:

```bash
pytest -v                                   # un renglón por prueba
pytest tests/test_espacios_cerrar.py        # un archivo
pytest -k "cliente_no_invitado"             # pruebas cuyo nombre contenga ese texto
pytest -x                                   # se detiene en la primera que falle
```

- **No hace falta levantar el servidor**: las pruebas usan el `TestClient` de FastAPI.
- **No tocan tus datos**: cada prueba crea su propia base de datos temporal con los datos de ejemplo, así que ninguna depende del orden ni deja rastro. La base de desarrollo `backend/data/app.db` no se usa.

### Qué cubre cada archivo

| Archivo | Pruebas | Qué comprueba |
| --- | --- | --- |
| `test_espacios.py` | 25 | Listas de abiertos y cerrados, orden, abrir un espacio y sus validaciones (reporte, invitados, nombre), detalle y aislamiento entre clientes |
| `test_workspace.py` | 5 | Métrica de espacios abiertos y permisos del workspace |
| `test_reportes.py` | 12 | Quién puede ver el HTML de un reporte (401, 403, 404, 200) |
| `test_aislamiento_bd.py` | 2 | Que cada prueba parta de una base de datos limpia |
| `test_mensajes_tabla.py` | 3 | La tabla `mensajes` y su esquema |
| `test_mensajes_listar.py` | 18 | Leer los mensajes de un espacio |
| `test_mensajes_escribir.py` | 25 | Escribir mensajes: permisos, validación del texto y espacio cerrado |
| `test_espacios_cerrar.py` | 16 | Cerrar un espacio y sus efectos |
| `test_espacios_invitar.py` | 22 | Invitar a un cliente |
| `test_espacios_quitar.py` | 21 | Quitar a un cliente y que pierda el acceso de inmediato |

## Frontend

Requiere Node 20 o superior. Desde la carpeta `frontend`:

```bash
cd frontend
npm install
npm run typecheck     # verificación de tipos (TypeScript)
npm run build         # compila; falla si hay errores
```

### Revisión manual de la pantalla de espacio

Con el backend en el puerto 8000 y `npm run dev` en el 5173, abre http://localhost:5173 y entra eligiendo un usuario (no hay contraseñas). Usuarios de ejemplo:

| Usuario | Rol |
| --- | --- |
| `u-laura` | Dueña del workspace de Pepsi |
| `u-diego` | Dueño del workspace de Grupo Modelo |
| `u-marta`, `u-sofia`, `u-carlos`, `u-elena`, `u-ruben` | Clientes |

Qué revisar, abriendo por ejemplo el espacio «Sabritas Food Pairing VM»:

1. **Como `u-laura`**: la columna derecha muestra Participantes, Mensajes, la caja para escribir y Acciones del dueño, en ese orden.
2. Escribe un mensaje: aparece a la derecha con tu nombre en negritas, la empresa y la hora.
3. En otra ventana, **como `u-marta`** (un navegador distinto o una ventana de incógnito): ve el mensaje a la izquierda, y **no** ve Acciones del dueño ni botones «Quitar». Si escribe, a la dueña le llega en menos de 10 segundos.
4. **Invitar**: elige a `u-ruben` y pulsa «Invitar»; aparece en Participantes sin recargar.
5. **Quitar**: pulsa «Quitar» junto a `u-ruben`; pide confirmación y desaparece. Si `u-ruben` abre el espacio, ve «No tienes acceso a este espacio».
6. **Cerrar espacio**: pide confirmación, la cabecera dice «ESPACIO · CERRADO» y la caja se reemplaza por el aviso de espacio cerrado.
7. **Muchos mensajes**: con más de unos 6 mensajes, la lista mantiene un alto fijo y aparece una barra de desplazamiento.
8. **Fallo de red**: detén el backend y envía un mensaje; aparece un error y el texto escrito se conserva.

El detalle de cada comportamiento esperado está en [`especificacion_ui.md`](especificacion_ui.md).

## Prueba manual de la API (Swagger)

Con el backend en marcha, abre http://localhost:8000/docs. Todas las rutas piden el campo `x-user-id` con el id del usuario que actúa (por ejemplo `u-laura`); sin él responden `401`. Los códigos esperados de cada ruta están en [`reglas_negocio.md`](reglas_negocio.md).

Estas pruebas **sí escriben en tu base de desarrollo**. Para dejarla como al inicio, detén el backend y borra la carpeta `backend/data/`; se recrea sola al arrancar.

## Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| `pytest` no se reconoce como comando | El entorno virtual no está activado. Actívalo, o usa `python -m pytest` |
| `ModuleNotFoundError: No module named 'app'` | Se corrió desde otra carpeta. Corre `pytest` dentro de `backend/` |
| Un `backend/.venv` que no funciona | Venía copiado de otra máquina: bórralo y crea uno nuevo |
| Docker | Las imágenes de ejecución no incluyen `pytest`; las pruebas se corren en un entorno local como el de arriba |
