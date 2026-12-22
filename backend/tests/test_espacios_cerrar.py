"""F-04: POST /api/espacios/{id}/cerrar cierra un espacio (solo el dueño de su workspace)."""

import re
import sqlite3

from app import db as app_db
from conftest import como

ISO_UTC = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"


def _cerrar(client, espacio_id, usuario_id=None):
    headers = como(usuario_id) if usuario_id else {}
    return client.post(f"/api/espacios/{espacio_id}/cerrar", headers=headers)


def _ver(client, espacio_id, usuario_id="u-laura"):
    return client.get(f"/api/espacios/{espacio_id}", headers=como(usuario_id))


def test_dueno_cierra_y_recibe_200_con_estatus_cerrado(client):
    resp = _cerrar(client, "esp-001", "u-laura")
    assert resp.status_code == 200
    cuerpo = resp.json()
    assert cuerpo["id"] == "esp-001"
    assert cuerpo["estatus"] == "cerrado"
    assert re.fullmatch(ISO_UTC, cuerpo["cerrado_en"])
    assert cuerpo["cerrado_en"].startswith("20")


def test_la_respuesta_tiene_la_misma_forma_que_el_detalle(client):
    cuerpo = _cerrar(client, "esp-001", "u-laura").json()
    assert cuerpo == _ver(client, "esp-001").json()
    assert {"workspace_id", "dueno", "reporte", "invitados"} <= set(cuerpo)


def test_al_cerrar_baja_la_metrica_de_espacios_abiertos(client):
    antes = client.get("/api/workspace", headers=como("u-laura")).json()
    assert antes["espacios_abiertos"] == 4
    _cerrar(client, "esp-001", "u-laura")
    despues = client.get("/api/workspace", headers=como("u-laura")).json()
    assert despues["espacios_abiertos"] == 3


def test_el_cerrado_aparece_primero_en_la_lista_de_cerrados(client):
    _cerrar(client, "esp-001", "u-laura")
    resp = client.get("/api/espacios?estatus=cerrado", headers=como("u-laura"))
    assert resp.status_code == 200
    assert [e["id"] for e in resp.json()] == ["esp-001", "esp-007", "esp-005", "esp-006"]


def test_el_cerrado_sale_de_la_lista_de_abiertos(client):
    _cerrar(client, "esp-001", "u-laura")
    resp = client.get("/api/espacios", headers=como("u-laura"))
    assert "esp-001" not in [e["id"] for e in resp.json()]


def test_cliente_invitado_recibe_403_y_el_espacio_sigue_abierto(client):
    resp = _cerrar(client, "esp-004", "u-marta")
    assert resp.status_code == 403
    assert resp.json()["detail"] == "Solo el dueño del workspace puede hacer esto"
    espacio = _ver(client, "esp-004").json()
    assert espacio["estatus"] == "abierto"
    assert espacio["cerrado_en"] is None


def test_cliente_sin_invitacion_recibe_403(client):
    resp = _cerrar(client, "esp-004", "u-ruben")
    assert resp.status_code == 403
    assert _ver(client, "esp-004").json()["estatus"] == "abierto"


def test_dueno_de_otro_workspace_recibe_403(client):
    resp = _cerrar(client, "esp-004", "u-diego")
    assert resp.status_code == 403
    assert _ver(client, "esp-004").json()["estatus"] == "abierto"


def test_cerrar_un_espacio_ya_cerrado_responde_409_y_conserva_la_fecha(client):
    resp = _cerrar(client, "esp-005", "u-laura")
    assert resp.status_code == 409
    assert resp.json()["detail"] == "El espacio ya está cerrado"
    assert _ver(client, "esp-005").json()["cerrado_en"] == "2024-04-30T18:00:00Z"


def test_cliente_cerrando_un_espacio_cerrado_recibe_403_antes_que_409(client):
    resp = _cerrar(client, "esp-005", "u-marta")
    assert resp.status_code == 403


def test_espacio_inexistente_responde_404(client):
    resp = _cerrar(client, "esp-no-existe", "u-laura")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Espacio no encontrado"


def test_sin_header_responde_401(client):
    assert _cerrar(client, "esp-001").status_code == 401


def test_usuario_inexistente_responde_401(client):
    assert _cerrar(client, "esp-001", "u-fantasma").status_code == 401


def test_cerrar_un_espacio_no_cambia_a_otro(client):
    _cerrar(client, "esp-001", "u-laura")
    otro = _ver(client, "esp-002").json()
    assert otro["estatus"] == "abierto"
    assert otro["cerrado_en"] is None


def test_en_un_espacio_recien_cerrado_no_se_escribe_pero_si_se_lee(client):
    _cerrar(client, "esp-004", "u-laura")
    escribir = client.post("/api/espacios/esp-004/mensajes", headers=como("u-laura"), json={"texto": "hola"})
    assert escribir.status_code == 409
    leer = client.get("/api/espacios/esp-004/mensajes", headers=como("u-laura"))
    assert leer.status_code == 200


def test_si_otra_peticion_cierra_primero_responde_409_y_no_pisa_la_fecha(client, monkeypatch):
    def ahora_con_carrera():
        conn = sqlite3.connect(app_db.DATABASE_PATH)
        try:
            conn.execute(
                "UPDATE espacios SET estatus = 'cerrado', cerrado_en = '2020-01-01T00:00:00Z' WHERE id = 'esp-001'"
            )
            conn.commit()
        finally:
            conn.close()
        return "2026-01-01T00:00:00Z"

    monkeypatch.setattr("app.routers.espacios.ahora", ahora_con_carrera)
    resp = _cerrar(client, "esp-001", "u-laura")
    assert resp.status_code == 409
    assert _ver(client, "esp-001").json()["cerrado_en"] == "2020-01-01T00:00:00Z"
