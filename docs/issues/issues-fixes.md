# Bitácora de correcciones

Registro, en el orden en que se hicieron, de cada issue de `issues-identificados.md` que se corrigió. Cada corrección es un commit con su test de regresión: primero se escribe el test y se comprueba que **falla** (rojo), luego se corrige y se comprueba que **pasa** (verde).

## Orden de trabajo

| Orden | Issue | Severidad | Título | Commit | Estado |
| --- | --- | --- | --- | --- | --- |
| 1 | ISS-09 | Medio | Los tests comparten una misma base de datos | `test: isolate database per test` | Corregido |
| 2 | ISS-01 | Crítico | Un cliente ve espacios a los que no fue invitado | `fix(espacios): list only the spaces a client was invited to` | Corregido |
| 3 | ISS-16 | Bajo | El comando de pruebas del README no funciona | `fix(tests): add pythonpath so plain pytest works` | Corregido |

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
