"""F-06: DELETE /api/espacios/{id}/invitados/{usuario_id} quita a un cliente (solo el dueño de su workspace)."""

import pytest

from conftest import como


def _quitar(client, espacio_id, usuario_id, actor=None):
    headers = como(actor) if actor else {}
    return client.delete(f"/api/espacios/{espacio_id}/invitados/{usuario_id}", headers=headers)


def _ver(client, espacio_id, actor):
    return client.get(f"/api/espacios/{espacio_id}", headers=como(actor))


def _ids_invitados(client, espacio_id, actor="u-diego"):
    return [i["id"] for i in _ver(client, espacio_id, actor).json()["invitados"]]


def _reporte(client, reporte_id, actor):
    return client.get(f"/api/reportes/{reporte_id}/html", headers=como(actor))


def test_dueno_quita_al_cliente_y_recibe_204_sin_cuerpo(client):
    r = _quitar(client, "esp-009", "u-elena", "u-diego")
    assert r.status_code == 204
    assert r.content == b""


def test_el_cliente_quitado_pierde_el_detalle_de_inmediato(client):
    assert _ver(client, "esp-009", "u-elena").status_code == 200
    _quitar(client, "esp-009", "u-elena", "u-diego")
    assert _ver(client, "esp-009", "u-elena").status_code == 403


def test_el_espacio_sale_de_la_lista_del_cliente_quitado(client):
    antes = client.get("/api/espacios", headers=como("u-elena")).json()
    assert "esp-009" in [e["id"] for e in antes]
    _quitar(client, "esp-009", "u-elena", "u-diego")
    despues = client.get("/api/espacios", headers=como("u-elena")).json()
    assert "esp-009" not in [e["id"] for e in despues]


def test_el_cliente_quitado_ya_no_lee_los_mensajes(client):
    assert client.get("/api/espacios/esp-009/mensajes", headers=como("u-elena")).status_code == 200
    _quitar(client, "esp-009", "u-elena", "u-diego")
    assert client.get("/api/espacios/esp-009/mensajes", headers=como("u-elena")).status_code == 403


def test_el_cliente_quitado_ya_no_escribe_mensajes(client):
    _quitar(client, "esp-009", "u-elena", "u-diego")
    r = client.post("/api/espacios/esp-009/mensajes", json={"texto": "hola"}, headers=como("u-elena"))
    assert r.status_code == 403
    assert client.get("/api/espacios/esp-009/mensajes", headers=como("u-diego")).json() == []


def test_el_cliente_quitado_pierde_el_reporte_si_era_su_unico_acceso(client):
    assert _reporte(client, "rep-005", "u-elena").status_code == 200
    _quitar(client, "esp-009", "u-elena", "u-diego")
    assert _reporte(client, "rep-005", "u-elena").status_code == 403


def test_el_detalle_del_dueno_ya_no_lista_al_cliente_quitado(client):
    assert "u-elena" in _ids_invitados(client, "esp-009")
    _quitar(client, "esp-009", "u-elena", "u-diego")
    assert "u-elena" not in _ids_invitados(client, "esp-009")


def test_el_reporte_sigue_visible_mientras_quede_otro_espacio_con_ese_reporte(client):
    # u-marta está invitada a esp-001, esp-004 y esp-005; los tres usan rep-001.
    assert _quitar(client, "esp-001", "u-marta", "u-laura").status_code == 204
    assert _reporte(client, "rep-001", "u-marta").status_code == 200
    assert _quitar(client, "esp-004", "u-marta", "u-laura").status_code == 204
    assert _reporte(client, "rep-001", "u-marta").status_code == 200
    assert _quitar(client, "esp-005", "u-marta", "u-laura").status_code == 204
    assert _reporte(client, "rep-001", "u-marta").status_code == 403


def test_los_mensajes_del_cliente_quitado_se_conservan(client):
    escrito = client.post("/api/espacios/esp-009/mensajes", json={"texto": "gracias"}, headers=como("u-elena"))
    assert escrito.status_code == 201
    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204
    mensajes = client.get("/api/espacios/esp-009/mensajes", headers=como("u-diego")).json()
    assert [(m["id"], m["texto"], m["autor"]["id"]) for m in mensajes] == [
        (escrito.json()["id"], "gracias", "u-elena")
    ]


@pytest.mark.parametrize("usuario_id", ["u-ruben", "u-inexistente", "u-diego"])
def test_quitar_a_quien_no_esta_invitado_responde_404_y_no_cambia_nada(client, usuario_id):
    antes = _ids_invitados(client, "esp-009")
    r = _quitar(client, "esp-009", usuario_id, "u-diego")
    assert r.status_code == 404
    assert r.json() == {"detail": "El cliente no está invitado a este espacio"}
    assert _ids_invitados(client, "esp-009") == antes


def test_quitar_dos_veces_responde_404_la_segunda(client):
    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204
    r = _quitar(client, "esp-009", "u-elena", "u-diego")
    assert r.status_code == 404
    assert r.json() == {"detail": "El cliente no está invitado a este espacio"}


def test_un_cliente_no_puede_quitar_ni_a_si_mismo_y_sigue_invitado(client):
    r = _quitar(client, "esp-009", "u-elena", "u-elena")
    assert r.status_code == 403
    assert "u-elena" in _ids_invitados(client, "esp-009")
    assert _ver(client, "esp-009", "u-elena").status_code == 200


def test_el_dueno_de_otro_workspace_recibe_403_y_no_cambia_nada(client):
    r = _quitar(client, "esp-009", "u-elena", "u-laura")
    assert r.status_code == 403
    assert "u-elena" in _ids_invitados(client, "esp-009")


def test_espacio_inexistente_responde_404(client):
    r = _quitar(client, "esp-999", "u-elena", "u-diego")
    assert r.status_code == 404
    assert r.json() == {"detail": "Espacio no encontrado"}


def test_sin_header_responde_401(client):
    assert _quitar(client, "esp-009", "u-elena").status_code == 401
    assert "u-elena" in _ids_invitados(client, "esp-009")


def test_usuario_del_header_inexistente_responde_401(client):
    assert _quitar(client, "esp-009", "u-elena", "u-fantasma").status_code == 401
    assert "u-elena" in _ids_invitados(client, "esp-009")


def test_se_puede_quitar_en_un_espacio_cerrado(client):
    r = _quitar(client, "esp-010", "u-elena", "u-diego")
    assert r.status_code == 204
    assert "u-elena" not in _ids_invitados(client, "esp-010")
    assert _ver(client, "esp-010", "u-elena").status_code == 403


def test_quitar_de_un_espacio_no_afecta_a_otro(client):
    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204
    assert _ver(client, "esp-010", "u-elena").status_code == 200


def test_el_cliente_quitado_puede_ser_invitado_de_nuevo_y_recupera_el_acceso(client):
    assert _quitar(client, "esp-009", "u-elena", "u-diego").status_code == 204
    assert _ver(client, "esp-009", "u-elena").status_code == 403
    r = client.post("/api/espacios/esp-009/invitados", json={"usuario_id": "u-elena"}, headers=como("u-diego"))
    assert r.status_code == 201
    assert _ver(client, "esp-009", "u-elena").status_code == 200
    assert _reporte(client, "rep-005", "u-elena").status_code == 200
