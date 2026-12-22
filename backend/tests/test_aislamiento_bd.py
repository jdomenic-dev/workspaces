"""ISS-09: cada test debe partir de una base de datos limpia con los datos de ejemplo.

Los dos tests dependen del orden de definicion a proposito: el primero escribe en la
base y el segundo comprueba que esa escritura no se filtro. Si la base se comparte
entre tests, el segundo falla.
"""

from conftest import como

ABIERTOS_DE_LAURA = {"esp-001", "esp-002", "esp-003", "esp-004"}


def test_a_un_test_escribe_en_la_base(client):
    resp = client.post(
        "/api/espacios",
        json={"nombre": "Espacio de otro test", "reporte_id": "rep-001"},
        headers=como("u-laura"),
    )
    assert resp.status_code == 201


def test_b_un_test_no_ve_lo_que_escribio_otro(client):
    resp = client.get("/api/espacios?estatus=abierto", headers=como("u-laura"))
    assert resp.status_code == 200
    assert {e["id"] for e in resp.json()} == ABIERTOS_DE_LAURA
