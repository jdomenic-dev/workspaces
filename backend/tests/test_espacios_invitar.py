"""F-05: POST /api/espacios/{id}/invitados invita a un cliente (solo el dueño de su workspace)."""

import re
import sqlite3

import pytest

from app import db as app_db
from app.routers import espacios as router_espacios
from conftest import como

ISO_UTC = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"


def _invitar(client, espacio_id, cuerpo, usuario_id=None):
    headers = como(usuario_id) if usuario_id else {}
    return client.post(f"/api/espacios/{espacio_id}/invitados", json=cuerpo, headers=headers)


def _ver(client, espacio_id, usuario_id="u-laura"):
    return client.get(f"/api/espacios/{espacio_id}", headers=como(usuario_id))


def _ids_invitados(client, espacio_id):
    return [i["id"] for i in _ver(client, espacio_id).json()["invitados"]]


def _total_invitaciones():
    conn = sqlite3.connect(app_db.DATABASE_PATH)
    try:
        return conn.execute("SELECT COUNT(*) FROM espacio_invitados").fetchone()[0]
    finally:
        conn.close()


def test_dueno_invita_y_recibe_201_con_la_forma_del_contrato(client):
    resp = _invitar(client, "esp-001", {"usuario_id": "u-ruben"}, "u-laura")
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert set(cuerpo) == {"id", "nombre", "empresa", "invitado_en"}
    assert cuerpo["id"] == "u-ruben"
    assert cuerpo["nombre"] == "Rubén Ortega"
    assert cuerpo["empresa"] == "Walmart"
    assert re.fullmatch(ISO_UTC, cuerpo["invitado_en"])
    assert cuerpo["invitado_en"].startswith("20")


def test_el_invitado_pasa_a_ver_el_espacio_y_el_dueno_lo_ve_en_la_lista(client):
    assert _ver(client, "esp-001", "u-ruben").status_code == 403
    invitado = _invitar(client, "esp-001", {"usuario_id": "u-ruben"}, "u-laura").json()

    resp = _ver(client, "esp-001", "u-ruben")
    assert resp.status_code == 200
    abiertos = client.get("/api/espacios", headers=como("u-ruben")).json()
    assert [e["id"] for e in abiertos] == ["esp-001"]
    en_detalle = [i for i in _ver(client, "esp-001").json()["invitados"] if i["id"] == "u-ruben"]
    assert en_detalle == [invitado]


def test_usuario_inexistente_responde_404_y_no_crea_nada(client):
    antes = _total_invitaciones()
    resp = _invitar(client, "esp-001", {"usuario_id": "u-fantasma"}, "u-laura")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Usuario no encontrado"}
    assert _total_invitaciones() == antes


@pytest.mark.parametrize("usuario_id", ["u-diego", "u-laura"])
def test_invitar_a_un_dueno_responde_422_y_no_crea_nada(client, usuario_id):
    antes = _total_invitaciones()
    resp = _invitar(client, "esp-001", {"usuario_id": usuario_id}, "u-laura")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Solo se puede invitar a usuarios de tipo cliente"}
    assert _total_invitaciones() == antes


def test_cliente_ya_invitado_responde_409_y_la_lista_no_cambia(client):
    antes = _ids_invitados(client, "esp-001")
    resp = _invitar(client, "esp-001", {"usuario_id": "u-marta"}, "u-laura")
    assert resp.status_code == 409
    assert resp.json() == {"detail": "El cliente ya está invitado a este espacio"}
    assert _ids_invitados(client, "esp-001") == antes


@pytest.mark.parametrize("actor", ["u-marta", "u-ruben", "u-diego"])
def test_quien_no_es_el_dueno_del_espacio_recibe_403_y_no_se_crea_nada(client, actor):
    antes = _total_invitaciones()
    resp = _invitar(client, "esp-001", {"usuario_id": "u-ruben"}, actor)
    assert resp.status_code == 403
    assert _total_invitaciones() == antes


def test_espacio_inexistente_responde_404(client):
    resp = _invitar(client, "esp-999", {"usuario_id": "u-ruben"}, "u-laura")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Espacio no encontrado"}


def test_sin_header_responde_401(client):
    assert _invitar(client, "esp-001", {"usuario_id": "u-ruben"}).status_code == 401


def test_usuario_del_header_inexistente_responde_401(client):
    assert _invitar(client, "esp-001", {"usuario_id": "u-ruben"}, "u-fantasma").status_code == 401


def test_cuerpo_invalido_de_un_cliente_responde_403_antes_que_422(client):
    assert _invitar(client, "esp-001", {}, "u-marta").status_code == 403


def test_cuerpo_invalido_en_espacio_inexistente_responde_404_antes_que_422(client):
    assert _invitar(client, "esp-999", {}, "u-laura").status_code == 404


@pytest.mark.parametrize("cuerpo", [{}, {"usuario_id": ""}, {"usuario_id": "   "}, {"usuario_id": 5}])
def test_cuerpo_invalido_del_dueno_responde_422_y_no_crea_nada(client, cuerpo):
    antes = _total_invitaciones()
    assert _invitar(client, "esp-001", cuerpo, "u-laura").status_code == 422
    assert _total_invitaciones() == antes


def test_el_usuario_id_se_recorta_antes_de_buscarlo(client):
    resp = _invitar(client, "esp-001", {"usuario_id": "  u-ruben  "}, "u-laura")
    assert resp.status_code == 201
    assert resp.json()["id"] == "u-ruben"


def test_se_puede_invitar_en_un_espacio_cerrado(client):
    assert _ver(client, "esp-005").json()["estatus"] == "cerrado"
    resp = _invitar(client, "esp-005", {"usuario_id": "u-ruben"}, "u-laura")
    assert resp.status_code == 201
    assert "u-ruben" in _ids_invitados(client, "esp-005")


def test_invitar_a_un_espacio_no_afecta_a_otro(client):
    _invitar(client, "esp-001", {"usuario_id": "u-ruben"}, "u-laura")
    assert _ver(client, "esp-002", "u-ruben").status_code == 403


def test_invitacion_repetida_por_carrera_responde_409_y_no_500(client, monkeypatch):
    """Otra petición invita al mismo cliente entre la comprobación y el INSERT."""
    original = router_espacios.ahora

    def ahora_con_carrera():
        conn = sqlite3.connect(app_db.DATABASE_PATH)
        try:
            conn.execute(
                "INSERT INTO espacio_invitados (espacio_id, usuario_id, invitado_en) VALUES (?, ?, ?)",
                ("esp-003", "u-ruben", "2020-01-01T00:00:00Z"),
            )
            conn.commit()
        finally:
            conn.close()
        return original()

    monkeypatch.setattr(router_espacios, "ahora", ahora_con_carrera)
    resp = _invitar(client, "esp-003", {"usuario_id": "u-ruben"}, "u-laura")
    assert resp.status_code == 409
    assert resp.json() == {"detail": "El cliente ya está invitado a este espacio"}
    invitados = _ver(client, "esp-003").json()["invitados"]
    assert [i["id"] for i in invitados].count("u-ruben") == 1
