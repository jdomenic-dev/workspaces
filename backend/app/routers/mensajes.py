import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..auth import usuario_actual
from ..db import db
from .espacios import _puede_ver, ahora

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


def _mensaje(fila: sqlite3.Row) -> dict:
    """Forma pública de un mensaje; la usan el GET (lista) y el POST (creado)."""
    return {
        "id": fila["id"],
        "texto": fila["texto"],
        "enviado_en": fila["enviado_en"],
        "autor": {"id": fila["autor_id"], "nombre": fila["autor_nombre"], "empresa": fila["autor_empresa"]},
    }


_SELECT_MENSAJE = """
    SELECT m.id, m.texto, m.enviado_en, u.id AS autor_id, u.nombre AS autor_nombre, u.empresa AS autor_empresa
    FROM mensajes m JOIN usuarios u ON u.id = m.autor_id
"""


@router.get("/espacios/{espacio_id}/mensajes")
def listar_mensajes(
    espacio: sqlite3.Row = Depends(espacio_participante),
    conn: sqlite3.Connection = Depends(db),
):
    """Mensajes del espacio, del más antiguo al más reciente. Un espacio cerrado también se lee."""
    filas = conn.execute(
        _SELECT_MENSAJE + " WHERE m.espacio_id = ? ORDER BY m.enviado_en, m.rowid",
        (espacio["id"],),
    ).fetchall()
    return [_mensaje(f) for f in filas]


class NuevoMensaje(BaseModel):
    texto: str = Field(min_length=1, max_length=2000)

    @field_validator("texto", mode="before")
    @classmethod
    def _recortar_texto(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor


@router.post("/espacios/{espacio_id}/mensajes", status_code=201)
def escribir_mensaje(
    datos: NuevoMensaje,
    espacio: sqlite3.Row = Depends(espacio_participante),
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Escribe un mensaje como el usuario de la sesión.

    Orden de validación: 401 -> 404 -> 403 (dependencias) -> 422 (cuerpo) -> 409 (espacio cerrado).
    """
    if espacio["estatus"] == "cerrado":
        raise HTTPException(status_code=409, detail="No se puede escribir en un espacio cerrado")
    mensaje_id = f"msg-{uuid.uuid4().hex[:8]}"
    conn.execute(
        "INSERT INTO mensajes (id, espacio_id, autor_id, texto, enviado_en) VALUES (?, ?, ?, ?, ?)",
        (mensaje_id, espacio["id"], usuario["id"], datos.texto, ahora()),
    )
    conn.commit()
    fila = conn.execute(_SELECT_MENSAJE + " WHERE m.id = ?", (mensaje_id,)).fetchone()
    return _mensaje(fila)
