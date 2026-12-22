from conftest import como


def test_sin_header_regresa_401(client):
    resp = client.get("/api/workspace")
    assert resp.status_code == 401


def test_cliente_no_ve_workspace(client):
    resp = client.get("/api/workspace", headers=como("u-marta"))
    assert resp.status_code == 403


def test_dueno_ve_su_workspace(client):
    resp = client.get("/api/workspace", headers=como("u-laura"))
    assert resp.status_code == 200
    datos = resp.json()
    assert datos["id"] == "ws-pepsi"
    assert datos["nombre"] == "Pepsi México"


def test_metrica_espacios_abiertos(client):
    resp = client.get("/api/workspace", headers=como("u-laura"))
    assert resp.status_code == 200
    datos = resp.json()
    # Pepsi: esp-001 a esp-004 abiertos; esp-005 a esp-007 cerrados (no cuentan).
    assert datos["espacios_abiertos"] == 4


def test_metrica_cuenta_solo_los_abiertos_de_su_workspace(client):
    resp = client.get("/api/workspace", headers=como("u-diego"))
    assert resp.status_code == 200
    # Grupo Modelo: esp-008 y esp-009 abiertos; esp-010 cerrado (no cuenta).
    assert resp.json()["espacios_abiertos"] == 2
