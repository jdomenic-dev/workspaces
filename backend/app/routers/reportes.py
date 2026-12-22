import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from ..auth import usuario_actual, workspace_de
from ..db import db

router = APIRouter(tags=["reportes"])

CARPETA_REPORTES = Path(__file__).resolve().parent.parent.parent / "reportes"


@router.get("/reportes")
def listar_reportes(
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Reportes disponibles en el workspace del dueño (para abrir un espacio)."""
    ws = workspace_de(conn, usuario)
    filas = conn.execute(
        "SELECT id, titulo FROM reportes WHERE workspace_id = ? ORDER BY titulo", (ws["id"],)
    ).fetchall()
    return [dict(f) for f in filas]


@router.get("/reportes/{reporte_id}/html")
def ver_reporte_html(
    reporte_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Entrega el HTML del reporte para embeberlo en la pantalla del espacio.

    Lo puede ver el dueño del workspace del reporte, o un cliente invitado a
    al menos un espacio (abierto o cerrado) que use ese reporte.
    """
    reporte = conn.execute("SELECT * FROM reportes WHERE id = ?", (reporte_id,)).fetchone()
    if reporte is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    if usuario["tipo"] == "dueno":
        permitido = conn.execute(
            "SELECT 1 FROM workspaces WHERE id = ? AND dueno_id = ?",
            (reporte["workspace_id"], usuario["id"]),
        ).fetchone()
    else:
        permitido = conn.execute(
            "SELECT 1 FROM espacio_invitados ei JOIN espacios e ON e.id = ei.espacio_id "
            "WHERE ei.usuario_id = ? AND e.reporte_id = ? LIMIT 1",
            (usuario["id"], reporte_id),
        ).fetchone()
    if permitido is None:
        raise HTTPException(status_code=403, detail="No tienes acceso a este reporte")
    archivo = CARPETA_REPORTES / reporte["archivo"]
    if not archivo.exists():
        raise HTTPException(status_code=404, detail="Archivo del reporte no disponible")
    return FileResponse(archivo, media_type="text/html")
