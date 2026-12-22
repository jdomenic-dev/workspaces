"""F-03: POST /api/espacios/{id}/mensajes escribe un mensaje (solo participantes, espacio abierto)."""

import re
import sqlite3

import pytest

from app import db as app_db
from conftest import como


def _filas():
    conn = sqlite3.connect(app_db.DATABASE_PATH)
    try:
        return conn.execute("SELECT id, espacio_id, autor_id, texto, enviado_en FROM mensajes").fetchall()
    finally:
        conn.close()


def _escribir(client, espacio_id, usuario_id, cuerpo):
    return client.post(f"/api/espacios/{espacio_id}/mensajes", headers=como(usuario_id), json=cuerpo)


def _listar(client, espacio_id, usuario_id):
    return client.get(f"/api/espacios/{espacio_id}/mensajes", headers=como(usuario_id))


def test_sin_header_responde_401(client):
    resp = client.post("/api/espacios/esp-001/mensajes", json={"texto": "hola"})
    assert resp.status_code == 401
    assert _filas() == []


def test_usuario_inexistente_responde_401(client):
    resp = _escribir(client, "esp-001", "u-fantasma", {"texto": "hola"})
    assert resp.status_code == 401
    assert _filas() == []


def test_espacio_inexistente_responde_404(client):
    resp = _escribir(client, "esp-no-existe", "u-laura", {"texto": "hola"})
    assert resp.status_code == 404
    assert _filas() == []


def test_dueno_escribe_y_recibe_201_con_la_forma_del_contrato(client):
    resp = _escribir(client, "esp-001", "u-laura", {"texto": "Hola equipo"})
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert set(cuerpo) == {"id", "texto", "enviado_en", "autor"}
    assert re.fullmatch(r"msg-[0-9a-f]{8}", cuerpo["id"])
    assert cuerpo["texto"] == "Hola equipo"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", cuerpo["enviado_en"])
    assert cuerpo["autor"] == {"id": "u-laura", "nombre": "Laura Méndez", "empresa": "Pepsi"}


def test_el_mensaje_creado_aparece_en_la_lista(client):
    creado = _escribir(client, "esp-001", "u-laura", {"texto": "Hola equipo"}).json()
    lista = _listar(client, "esp-001", "u-laura").json()
    assert lista == [creado]


def test_cliente_invitado_escribe_y_es_el_autor(client):
    resp = _escribir(client, "esp-001", "u-marta", {"texto": "Gracias"})
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert cuerpo["texto"] == "Gracias"
    assert cuerpo["autor"]["id"] == "u-marta"
    filas = _filas()
    assert len(filas) == 1
    assert filas[0][1:4] == ("esp-001", "u-marta", "Gracias")


def test_cliente_no_invitado_responde_403_y_no_crea_nada(client):
    resp = _escribir(client, "esp-001", "u-ruben", {"texto": "hola"})
    assert resp.status_code == 403
    assert _filas() == []


def test_dueno_de_otro_workspace_responde_403_y_no_crea_nada(client):
    resp = _escribir(client, "esp-001", "u-diego", {"texto": "hola"})
    assert resp.status_code == 403
    assert _filas() == []


def test_dos_mensajes_se_listan_del_mas_antiguo_al_mas_reciente(client):
    _escribir(client, "esp-001", "u-laura", {"texto": "primero"})
    _escribir(client, "esp-001", "u-marta", {"texto": "segundo"})
    textos = [m["texto"] for m in _listar(client, "esp-001", "u-laura").json()]
    assert textos == ["primero", "segundo"]


@pytest.mark.parametrize(
    "cuerpo",
    [{}, {"texto": ""}, {"texto": "   "}, {"texto": "a" * 2001}, {"texto": 123}, {"texto": None}],
    ids=["faltante", "vacio", "solo-espacios", "2001-caracteres", "no-string", "nulo"],
)
def test_texto_invalido_responde_422_y_no_crea_nada(client, cuerpo):
    resp = _escribir(client, "esp-001", "u-laura", cuerpo)
    assert resp.status_code == 422
    assert _filas() == []


def test_texto_de_2000_caracteres_se_acepta(client):
    texto = "a" * 2000
    resp = _escribir(client, "esp-001", "u-laura", {"texto": texto})
    assert resp.status_code == 201
    assert resp.json()["texto"] == texto
    assert [f[3] for f in _filas()] == [texto]


def test_el_texto_se_guarda_recortado(client):
    resp = _escribir(client, "esp-001", "u-laura", {"texto": "  hola  "})
    assert resp.status_code == 201
    assert resp.json()["texto"] == "hola"
    assert [f[3] for f in _filas()] == ["hola"]


def test_espacio_cerrado_responde_409_al_dueno_y_no_crea_nada(client):
    resp = _escribir(client, "esp-005", "u-laura", {"texto": "hola"})
    assert resp.status_code == 409
    assert resp.json()["detail"] == "No se puede escribir en un espacio cerrado"
    assert _filas() == []


def test_espacio_cerrado_responde_409_al_cliente_invitado_y_no_crea_nada(client):
    resp = _escribir(client, "esp-005", "u-marta", {"texto": "hola"})
    assert resp.status_code == 409
    assert _filas() == []


def test_orden_422_antes_que_409(client):
    resp = _escribir(client, "esp-005", "u-laura", {"texto": "   "})
    assert resp.status_code == 422
    assert _filas() == []


def test_orden_403_antes_que_422(client):
    resp = _escribir(client, "esp-001", "u-ruben", {"texto": "   "})
    assert resp.status_code == 403
    assert _filas() == []


def test_orden_404_antes_que_422(client):
    resp = _escribir(client, "esp-no-existe", "u-laura", {"texto": "   "})
    assert resp.status_code == 404
    assert _filas() == []


def test_orden_403_antes_que_409(client):
    resp = _escribir(client, "esp-005", "u-ruben", {"texto": "hola"})
    assert resp.status_code == 403
    assert _filas() == []


def test_campos_extra_del_cuerpo_se_ignoran(client):
    cuerpo = {
        "texto": "x",
        "autor_id": "u-diego",
        "espacio_id": "esp-002",
        "id": "msg-fake",
        "enviado_en": "2000-01-01T00:00:00Z",
    }
    resp = _escribir(client, "esp-001", "u-laura", cuerpo)
    assert resp.status_code == 201
    creado = resp.json()
    assert creado["autor"]["id"] == "u-laura"
    assert creado["id"] != "msg-fake"
    assert creado["enviado_en"] != "2000-01-01T00:00:00Z"
    filas = _filas()
    assert len(filas) == 1
    assert filas[0][1] == "esp-001"
    assert filas[0][2] == "u-laura"
    assert _listar(client, "esp-002", "u-laura").json() == []


def test_texto_con_html_se_guarda_y_se_devuelve_como_texto_plano(client):
    texto = "<b>hola</b><script>alert(1)</script>"
    resp = _escribir(client, "esp-001", "u-laura", {"texto": texto})
    assert resp.status_code == 201
    assert resp.json()["texto"] == texto
    assert _listar(client, "esp-001", "u-laura").json()[0]["texto"] == texto
    assert [f[3] for f in _filas()] == [texto]
