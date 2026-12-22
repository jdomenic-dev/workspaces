import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..auth import usuario_actual
from ..db import db
from .espacios import _puede_ver

router = APIRouter(tags=["mensajes"])


def espacio_participante(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
) -> sqlite3.Row:
    """Regresa el espacio si el usuario es participante (dueño del workspace o invitado).

    Orden de validación: 401 (usuario_actual) -> 404 -> 403.
    """
    espacio = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    if espacio is None:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    if not _puede_ver(conn, usuario, espacio):
        raise HTTPException(status_code=403, detail="No tienes acceso a este espacio")
    return espacio


@router.get("/espacios/{espacio_id}/mensajes")
def listar_mensajes(
    espacio: sqlite3.Row = Depends(espacio_participante),
    conn: sqlite3.Connection = Depends(db),
):
    """Mensajes del espacio, del más antiguo al más reciente. Un espacio cerrado también se lee."""
    filas = conn.execute(
        """
        SELECT m.id, m.texto, m.enviado_en, u.id AS autor_id, u.nombre AS autor_nombre, u.empresa AS autor_empresa
        FROM mensajes m JOIN usuarios u ON u.id = m.autor_id
        WHERE m.espacio_id = ?
        ORDER BY m.enviado_en, m.rowid
        """,
        (espacio["id"],),
    ).fetchall()
    return [
        {
            "id": f["id"],
            "texto": f["texto"],
            "enviado_en": f["enviado_en"],
            "autor": {"id": f["autor_id"], "nombre": f["autor_nombre"], "empresa": f["autor_empresa"]},
        }
        for f in filas
    ]
