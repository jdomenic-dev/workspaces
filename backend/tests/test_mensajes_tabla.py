"""F-01: la tabla `mensajes` existe tal como la describe docs/diccionario_datos.md."""

import sqlite3

from app import db as app_db


def _consultar(sql):
    conn = sqlite3.connect(app_db.DATABASE_PATH)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_tabla_mensajes_tiene_las_columnas_del_diccionario(client):
    # (nombre, tipo, obligatorio, es llave primaria)
    columnas = {(f[1], f[2], bool(f[3]), bool(f[5])) for f in _consultar("PRAGMA table_info(mensajes)")}
    assert columnas == {
        ("id", "TEXT", False, True),
        ("espacio_id", "TEXT", True, False),
        ("autor_id", "TEXT", True, False),
        ("texto", "TEXT", True, False),
        ("enviado_en", "TEXT", True, False),
    }


def test_mensajes_referencia_a_espacios_y_usuarios(client):
    referencias = {(f[3], f[2], f[4]) for f in _consultar("PRAGMA foreign_key_list(mensajes)")}
    assert referencias == {("espacio_id", "espacios", "id"), ("autor_id", "usuarios", "id")}


def test_iniciar_de_nuevo_conserva_los_datos(client):
    # El esquema se vuelve a aplicar en cada arranque: no debe fallar ni duplicar el seed.
    antes = _consultar("SELECT COUNT(*) FROM usuarios")
    app_db.init_db()
    assert _consultar("SELECT COUNT(*) FROM usuarios") == antes
    assert _consultar("SELECT COUNT(*) FROM mensajes") == [(0,)]
