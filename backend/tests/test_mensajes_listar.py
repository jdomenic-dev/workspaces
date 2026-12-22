"""F-02: GET /api/espacios/{id}/mensajes lista los mensajes de un espacio (solo participantes)."""

import sqlite3

from app import db as app_db
from conftest import como


def _insertar(mensajes):
    """Inserta filas (id, espacio_id, autor_id, texto, enviado_en) directo en la base del test."""
    conn = sqlite3.connect(app_db.DATABASE_PATH)
    try:
        for fila in mensajes:
            conn.execute(
                "INSERT INTO mensajes (id, espacio_id, autor_id, texto, enviado_en) VALUES (?, ?, ?, ?, ?)",
                fila,
            )
        conn.commit()
    finally:
        conn.close()


def _listar(client, espacio_id, usuario_id):
    return client.get(f"/api/espacios/{espacio_id}/mensajes", headers=como(usuario_id))


def test_sin_header_responde_401(client):
    resp = client.get("/api/espacios/esp-001/mensajes")
    assert resp.status_code == 401


def test_usuario_desconocido_responde_401(client):
    resp = _listar(client, "esp-001", "u-nadie")
    assert resp.status_code == 401


def test_espacio_inexistente_responde_404(client):
    resp = _listar(client, "esp-nope", "u-laura")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Espacio no encontrado"


def test_dueno_lista_espacio_vacio(client):
    resp = _listar(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    assert resp.json() == []


def test_cliente_invitado_puede_listar(client):
    _insertar([("m-1", "esp-001", "u-laura", "Hola", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-001", "u-marta")
    assert resp.status_code == 200
    assert [m["id"] for m in resp.json()] == ["m-1"]


def test_dueno_puede_listar(client):
    _insertar([("m-1", "esp-001", "u-marta", "Hola", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    assert [m["id"] for m in resp.json()] == ["m-1"]


def test_cliente_no_invitado_responde_403(client):
    resp = _listar(client, "esp-001", "u-ruben")
    assert resp.status_code == 403
    assert resp.json()["detail"] == "No tienes acceso a este espacio"


def test_cliente_invitado_solo_a_otros_espacios_responde_403(client):
    resp = _listar(client, "esp-001", "u-sofia")
    assert resp.status_code == 403


def test_dueno_de_otro_workspace_responde_403(client):
    resp = _listar(client, "esp-001", "u-diego")
    assert resp.status_code == 403


def test_forma_exacta_del_mensaje(client):
    _insertar([("m-1", "esp-001", "u-marta", "Hola equipo", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    assert resp.json() == [
        {
            "id": "m-1",
            "texto": "Hola equipo",
            "enviado_en": "2024-06-01T10:00:00Z",
            "autor": {"id": "u-marta", "nombre": "Marta Solís", "empresa": "Sabritas"},
        }
    ]


def test_autor_dueno_toma_datos_de_usuarios(client):
    _insertar([("m-1", "esp-001", "u-laura", "Bienvenida", "2024-06-01T10:00:00Z")])
    msg = _listar(client, "esp-001", "u-marta").json()[0]
    assert msg["autor"] == {"id": "u-laura", "nombre": "Laura Méndez", "empresa": "Pepsi"}


def test_orden_del_mas_antiguo_al_mas_reciente(client):
    _insertar(
        [
            ("m-c", "esp-001", "u-laura", "tercero", "2024-06-03T10:00:00Z"),
            ("m-a", "esp-001", "u-marta", "primero", "2024-06-01T10:00:00Z"),
            ("m-b", "esp-001", "u-laura", "segundo", "2024-06-02T10:00:00Z"),
        ]
    )
    resp = _listar(client, "esp-001", "u-laura")
    assert [m["id"] for m in resp.json()] == ["m-a", "m-b", "m-c"]


def test_empate_de_fecha_se_ordena_por_insercion(client):
    # Ids en orden alfabético inverso al de inserción: el desempate no puede ser por id.
    _insertar(
        [
            ("m-z", "esp-001", "u-laura", "primero insertado", "2024-06-01T10:00:00Z"),
            ("m-a", "esp-001", "u-marta", "segundo insertado", "2024-06-01T10:00:00Z"),
            ("m-0", "esp-001", "u-laura", "anterior", "2024-05-31T10:00:00Z"),
        ]
    )
    resp = _listar(client, "esp-001", "u-laura")
    assert [m["id"] for m in resp.json()] == ["m-0", "m-z", "m-a"]


def test_espacio_cerrado_se_puede_leer_como_dueno(client):
    _insertar([("m-1", "esp-005", "u-marta", "Cierre", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-005", "u-laura")
    assert resp.status_code == 200
    assert [m["id"] for m in resp.json()] == ["m-1"]


def test_espacio_cerrado_se_puede_leer_como_cliente_invitado(client):
    _insertar([("m-1", "esp-005", "u-laura", "Cierre", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-005", "u-marta")
    assert resp.status_code == 200
    assert [m["id"] for m in resp.json()] == ["m-1"]


def test_mensajes_de_un_espacio_no_aparecen_en_otro(client):
    _insertar(
        [
            ("m-1", "esp-001", "u-laura", "en 001", "2024-06-01T10:00:00Z"),
            ("m-4", "esp-004", "u-laura", "en 004", "2024-06-01T11:00:00Z"),
        ]
    )
    assert [m["id"] for m in _listar(client, "esp-001", "u-laura").json()] == ["m-1"]
    assert [m["id"] for m in _listar(client, "esp-004", "u-marta").json()] == ["m-4"]


def test_403_antes_de_devolver_mensajes_aunque_existan(client):
    _insertar([("m-1", "esp-001", "u-laura", "secreto", "2024-06-01T10:00:00Z")])
    resp = _listar(client, "esp-001", "u-ruben")
    assert resp.status_code == 403
    assert "secreto" not in resp.text


def test_404_antes_que_403_para_cliente_no_invitado(client):
    resp = _listar(client, "esp-nope", "u-ruben")
    assert resp.status_code == 404
