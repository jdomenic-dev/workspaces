import pytest
from conftest import como


def test_dueno_lista_sus_abiertos(client):
    resp = client.get("/api/espacios?estatus=abierto", headers=como("u-laura"))
    assert resp.status_code == 200
    ids = {e["id"] for e in resp.json()}
    assert ids == {"esp-001", "esp-002", "esp-003", "esp-004"}


def test_dueno_lista_sus_cerrados(client):
    resp = client.get("/api/espacios?estatus=cerrado", headers=como("u-laura"))
    assert resp.status_code == 200
    ids = {e["id"] for e in resp.json()}
    assert ids == {"esp-005", "esp-006", "esp-007"}


def test_estatus_invalido_regresa_422(client):
    resp = client.get("/api/espacios?estatus=pausado", headers=como("u-laura"))
    assert resp.status_code == 422


def test_dueno_abre_espacio(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Sabritas Q3", "reporte_id": "rep-001", "invitados": ["u-marta"]},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201
    datos = resp.json()
    assert datos["estatus"] == "abierto"
    assert datos["nombre"] == "Sabritas Q3"

    detalle = client.get(f"/api/espacios/{datos['id']}", headers=como("u-laura"))
    assert detalle.status_code == 200
    assert [i["id"] for i in detalle.json()["invitados"]] == ["u-marta"]


def test_cliente_no_puede_abrir_espacio(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Intento", "reporte_id": "rep-001"},
        headers=como("u-marta"),
    )
    assert resp.status_code == 403


def test_nombre_vacio_regresa_422(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert resp.status_code == 422


def test_invitado_ve_detalle(client):
    resp = client.get("/api/espacios/esp-001", headers=como("u-marta"))
    assert resp.status_code == 200
    assert resp.json()["reporte"]["id"] == "rep-001"


def test_no_invitado_no_ve_detalle(client):
    resp = client.get("/api/espacios/esp-001", headers=como("u-ruben"))
    assert resp.status_code == 403


def test_espacio_inexistente_regresa_404(client):
    resp = client.get("/api/espacios/esp-nope", headers=como("u-laura"))
    assert resp.status_code == 404


# ISS-01: un cliente solo lista los espacios donde fue invitado (regla central).
# Segun el seed: usuario, ids abiertos esperados, ids cerrados esperados.
# u-sofia es cliente de dos duenos (Pepsi y Grupo Modelo) y ve ambos; u-ruben no tiene invitaciones.
INVITACIONES_POR_CLIENTE = [
    ("u-marta", {"esp-001", "esp-004"}, {"esp-005"}),
    ("u-sofia", {"esp-002", "esp-003", "esp-008"}, {"esp-006"}),
    ("u-carlos", {"esp-003"}, {"esp-007"}),
    ("u-elena", {"esp-009"}, {"esp-010"}),
    ("u-ruben", set(), set()),
]


@pytest.mark.parametrize(("usuario", "abiertos", "cerrados"), INVITACIONES_POR_CLIENTE)
def test_cliente_solo_lista_espacios_donde_esta_invitado(client, usuario, abiertos, cerrados):
    for estatus, esperados in (("abierto", abiertos), ("cerrado", cerrados)):
        resp = client.get(f"/api/espacios?estatus={estatus}", headers=como(usuario))
        assert resp.status_code == 200
        assert {e["id"] for e in resp.json()} == esperados, f"{usuario} / {estatus}"


# ISS-04: el reporte de un espacio nuevo debe existir y ser del workspace del dueno (422).
@pytest.mark.parametrize("reporte_id", ["rep-004", "NO-EXISTE"])
def test_abrir_espacio_con_reporte_ajeno_o_inexistente_regresa_422(client, reporte_id):
    abiertos_antes = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()

    resp = client.post(
        "/api/espacios",
        json={"nombre": "Reporte invalido", "reporte_id": reporte_id},
        headers=como("u-laura"),
    )

    assert resp.status_code == 422
    abiertos_despues = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()
    assert [e["id"] for e in abiertos_despues] == [e["id"] for e in abiertos_antes]


# ISS-05: los invitados deben existir (404) y ser clientes (422); si alguno falla no se crea nada.
@pytest.mark.parametrize(
    ("invitados", "codigo"),
    [
        (["fantasma"], 404),
        (["u-marta", "fantasma"], 404),
        (["u-diego"], 422),  # dueno de otro workspace
        (["u-laura"], 422),  # el propio dueno
        (["fantasma", "u-diego"], 404),  # 404 antes que 422
    ],
)
def test_abrir_espacio_valida_invitados(client, invitados, codigo):
    antes = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()

    resp = client.post(
        "/api/espacios",
        json={"nombre": "Invitados invalidos", "reporte_id": "rep-001", "invitados": invitados},
        headers=como("u-laura"),
    )

    assert resp.status_code == codigo
    despues = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()
    assert [e["id"] for e in despues] == [e["id"] for e in antes]


# ISS-06: los cerrados van por fecha de cierre (mas reciente primero); los abiertos, por fecha de creacion.
def test_cerrados_se_ordenan_por_fecha_de_cierre(client):
    resp = client.get("/api/espacios?estatus=cerrado", headers=como("u-laura"))
    assert resp.status_code == 200
    # cerrado_en: esp-007 (15-may), esp-005 (30-abr), esp-006 (10-abr)
    assert [e["id"] for e in resp.json()] == ["esp-007", "esp-005", "esp-006"]


def test_abiertos_siguen_ordenados_por_fecha_de_creacion(client):
    resp = client.get("/api/espacios?estatus=abierto", headers=como("u-laura"))
    assert resp.status_code == 200
    # creado_en: esp-003 (15-ago), esp-002 (2-jul), esp-001 (10-jun), esp-004 (20-may)
    assert [e["id"] for e in resp.json()] == ["esp-003", "esp-002", "esp-001", "esp-004"]


# ISS-10: un nombre de solo espacios es invalido (422); los espacios de los extremos se recortan.
def test_nombre_de_solo_espacios_regresa_422(client):
    antes = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()

    resp = client.post(
        "/api/espacios",
        json={"nombre": "   ", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )

    assert resp.status_code == 422
    despues = client.get("/api/espacios?estatus=abierto", headers=como("u-laura")).json()
    assert [e["id"] for e in despues] == [e["id"] for e in antes]


def test_nombre_se_guarda_sin_espacios_en_los_extremos(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "  Sabritas Q4  ", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201
    assert resp.json()["nombre"] == "Sabritas Q4"
