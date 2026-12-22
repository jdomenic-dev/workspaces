"""ISS-02: el HTML del reporte exige autenticación y autorización."""
from conftest import como


def test_sin_header_responde_401(client):
    r = client.get("/api/reportes/rep-001/html")
    assert r.status_code == 401


def test_query_usuario_id_ya_no_autentica(client):
    r = client.get("/api/reportes/rep-001/html?usuario_id=u-laura")
    assert r.status_code == 401


def test_usuario_desconocido_responde_401(client):
    r = client.get("/api/reportes/rep-001/html", headers=como("nadie"))
    assert r.status_code == 401


def test_reporte_inexistente_responde_404(client):
    r = client.get("/api/reportes/NO-EXISTE/html", headers=como("u-laura"))
    assert r.status_code == 404


def test_cliente_sin_invitaciones_responde_403(client):
    r = client.get("/api/reportes/rep-001/html", headers=como("u-ruben"))
    assert r.status_code == 403


def test_cliente_invitado_solo_a_otros_reportes_responde_403(client):
    r = client.get("/api/reportes/rep-002/html", headers=como("u-marta"))
    assert r.status_code == 403


def test_cliente_invitado_a_espacio_abierto_con_el_reporte_puede_verlo(client):
    r = client.get("/api/reportes/rep-001/html", headers=como("u-marta"))
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_cliente_invitado_solo_por_espacio_cerrado_puede_verlo(client):
    r = client.get("/api/reportes/rep-004/html", headers=como("u-elena"))
    assert r.status_code == 200


def test_dueno_del_workspace_del_reporte_puede_verlo(client):
    r = client.get("/api/reportes/rep-001/html", headers=como("u-laura"))
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_dueno_de_otro_workspace_responde_403(client):
    r = client.get("/api/reportes/rep-001/html", headers=como("u-diego"))
    assert r.status_code == 403


def test_listado_de_reportes_del_dueno_no_cambia(client):
    r = client.get("/api/reportes", headers=como("u-laura"))
    assert r.status_code == 200
    assert {x["id"] for x in r.json()} == {"rep-001", "rep-002", "rep-003"}


def test_reporte_inexistente_responde_404_antes_que_403(client):
    # Orden de validaciones acordado (docs/decisiones_abiertas.md): 401 -> 404 -> 403.
    # u-ruben no tiene acceso a nada, pero un reporte que no existe es 404, no 403.
    resp = client.get("/api/reportes/NO-EXISTE/html", headers=como("u-ruben"))
    assert resp.status_code == 404
