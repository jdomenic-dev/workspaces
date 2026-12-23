import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator

from ..auth import usuario_actual, workspace_de
from ..db import db

router = APIRouter(tags=["espacios"])

Estatus = Literal["abierto", "cerrado"]


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resumen(fila: sqlite3.Row) -> dict:
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "estatus": fila["estatus"],
        "reporte_id": fila["reporte_id"],
        "creado_en": fila["creado_en"],
        "cerrado_en": fila["cerrado_en"],
    }


def _espacios_visibles(conn: sqlite3.Connection, usuario: sqlite3.Row, estatus: Estatus) -> list[sqlite3.Row]:
    """El dueño ve los espacios de su workspace; el cliente, los espacios donde fue invitado."""
    # Los cerrados van por fecha de cierre; los abiertos, por fecha de creación (más reciente primero).
    orden = "e.cerrado_en" if estatus == "cerrado" else "e.creado_en"
    if usuario["tipo"] == "dueno":
        ws = workspace_de(conn, usuario)
        return conn.execute(
            f"""
            SELECT e.* FROM espacios e
            WHERE e.workspace_id = ? AND e.estatus = ?
            ORDER BY {orden} DESC
            """,
            (ws["id"], estatus),
        ).fetchall()
    return conn.execute(
        f"""
        SELECT DISTINCT e.* FROM espacios e
        JOIN espacio_invitados ei ON ei.espacio_id = e.id
        WHERE ei.usuario_id = ? AND e.estatus = ?
        ORDER BY {orden} DESC
        """,
        (usuario["id"], estatus),
    ).fetchall()


def _puede_ver(conn: sqlite3.Connection, usuario: sqlite3.Row, espacio: sqlite3.Row) -> bool:
    if usuario["tipo"] == "dueno":
        ws = conn.execute("SELECT id FROM workspaces WHERE dueno_id = ?", (usuario["id"],)).fetchone()
        return ws is not None and ws["id"] == espacio["workspace_id"]
    invitado = conn.execute(
        "SELECT 1 FROM espacio_invitados WHERE espacio_id = ? AND usuario_id = ?",
        (espacio["id"], usuario["id"]),
    ).fetchone()
    return invitado is not None


@router.get("/espacios")
def listar_espacios(
    estatus: Estatus = Query(default="abierto"),
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    filas = _espacios_visibles(conn, usuario, estatus)
    return [_resumen(f) for f in filas]


class NuevoEspacio(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    reporte_id: str
    invitados: list[str] = Field(default_factory=list)

    @field_validator("nombre", mode="before")
    @classmethod
    def _recortar_nombre(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor


@router.post("/espacios", status_code=201)
def crear_espacio(
    datos: NuevoEspacio,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Abre un espacio nuevo en el workspace del dueño y deja invitados a los clientes indicados."""
    ws = workspace_de(conn, usuario)
    ids_invitados = set(datos.invitados)
    if ids_invitados:
        marcas = ",".join("?" * len(ids_invitados))
        tipos = dict(
            conn.execute(f"SELECT id, tipo FROM usuarios WHERE id IN ({marcas})", list(ids_invitados)).fetchall()
        )
        faltantes = ids_invitados - tipos.keys()
        if faltantes:
            raise HTTPException(status_code=404, detail=f"Usuario invitado no encontrado: {sorted(faltantes)[0]}")
        if any(tipo != "cliente" for tipo in tipos.values()):
            raise HTTPException(status_code=422, detail="Solo se puede invitar a usuarios de tipo cliente")
    reporte = conn.execute(
        "SELECT 1 FROM reportes WHERE id = ? AND workspace_id = ?", (datos.reporte_id, ws["id"])
    ).fetchone()
    if reporte is None:
        raise HTTPException(status_code=422, detail="El reporte no existe o no pertenece a tu workspace")
    espacio_id = f"esp-{uuid.uuid4().hex[:8]}"
    creado = ahora()
    conn.execute(
        "INSERT INTO espacios (id, workspace_id, reporte_id, nombre, estatus, creado_en, cerrado_en) "
        "VALUES (?, ?, ?, ?, 'abierto', ?, NULL)",
        (espacio_id, ws["id"], datos.reporte_id, datos.nombre.strip(), creado),
    )
    for usuario_id in datos.invitados:
        conn.execute(
            "INSERT OR IGNORE INTO espacio_invitados (espacio_id, usuario_id, invitado_en) VALUES (?, ?, ?)",
            (espacio_id, usuario_id, creado),
        )
    conn.commit()
    fila = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    return _resumen(fila)


@router.get("/espacios/{espacio_id}")
def ver_espacio(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    espacio = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    if espacio is None:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    if not _puede_ver(conn, usuario, espacio):
        raise HTTPException(status_code=403, detail="No tienes acceso a este espacio")

    return _detalle_espacio(conn, espacio)


def _detalle_espacio(conn: sqlite3.Connection, espacio: sqlite3.Row) -> dict:
    """Arma el detalle de un espacio: resumen, dueño, reporte e invitados."""
    reporte = conn.execute(
        "SELECT id, titulo FROM reportes WHERE id = ?", (espacio["reporte_id"],)
    ).fetchone()
    invitados = conn.execute(
        """
        SELECT u.id, u.nombre, u.empresa, ei.invitado_en
        FROM espacio_invitados ei JOIN usuarios u ON u.id = ei.usuario_id
        WHERE ei.espacio_id = ?
        ORDER BY ei.invitado_en
        """,
        (espacio["id"],),
    ).fetchall()
    dueno = conn.execute(
        "SELECT u.id, u.nombre, u.empresa FROM workspaces w JOIN usuarios u ON u.id = w.dueno_id "
        "WHERE w.id = ?",
        (espacio["workspace_id"],),
    ).fetchone()
    return {
        **_resumen(espacio),
        "workspace_id": espacio["workspace_id"],
        "dueno": dict(dueno),
        "reporte": dict(reporte) if reporte else None,
        "invitados": [dict(i) for i in invitados],
    }


def _espacio_del_dueno(conn: sqlite3.Connection, usuario: sqlite3.Row, espacio_id: str) -> sqlite3.Row:
    """Regresa el espacio si existe y el usuario es el dueño de su workspace (404 -> 403)."""
    espacio = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    if espacio is None:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
    es_dueno = False
    if usuario["tipo"] == "dueno":
        ws = conn.execute("SELECT id FROM workspaces WHERE dueno_id = ?", (usuario["id"],)).fetchone()
        es_dueno = ws is not None and ws["id"] == espacio["workspace_id"]
    if not es_dueno:
        raise HTTPException(status_code=403, detail="Solo el dueño del workspace puede hacer esto")
    return espacio


@router.post("/espacios/{espacio_id}/cerrar")
def cerrar_espacio(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
):
    """Cierra un espacio abierto. Solo el dueño del workspace; uno ya cerrado responde 409."""
    espacio = _espacio_del_dueno(conn, usuario, espacio_id)
    if espacio["estatus"] == "cerrado":
        raise HTTPException(status_code=409, detail="El espacio ya está cerrado")
    # El UPDATE condicionado evita pisar la fecha si otra petición cerró primero.
    cambio = conn.execute(
        "UPDATE espacios SET estatus = 'cerrado', cerrado_en = ? WHERE id = ? AND estatus = 'abierto'",
        (ahora(), espacio_id),
    )
    if cambio.rowcount == 0:
        conn.rollback()
        raise HTTPException(status_code=409, detail="El espacio ya está cerrado")
    conn.commit()
    fila = conn.execute("SELECT * FROM espacios WHERE id = ?", (espacio_id,)).fetchone()
    return _detalle_espacio(conn, fila)


def espacio_del_dueno(
    espacio_id: str,
    usuario: sqlite3.Row = Depends(usuario_actual),
    conn: sqlite3.Connection = Depends(db),
) -> sqlite3.Row:
    """Dependencia: 401 -> 404 -> 403 antes de validar el cuerpo (que da 422)."""
    return _espacio_del_dueno(conn, usuario, espacio_id)


class NuevoInvitado(BaseModel):
    usuario_id: str = Field(min_length=1)

    @field_validator("usuario_id", mode="before")
    @classmethod
    def _recortar_usuario_id(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor


@router.post("/espacios/{espacio_id}/invitados", status_code=201)
def invitar_cliente(
    datos: NuevoInvitado,
    espacio: sqlite3.Row = Depends(espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Invita a un cliente a un espacio (abierto o cerrado). Solo el dueño del workspace."""
    invitado = conn.execute(
        "SELECT id, nombre, empresa, tipo FROM usuarios WHERE id = ?", (datos.usuario_id,)
    ).fetchone()
    if invitado is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if invitado["tipo"] != "cliente":
        raise HTTPException(status_code=422, detail="Solo se puede invitar a usuarios de tipo cliente")
    ya_invitado = conn.execute(
        "SELECT 1 FROM espacio_invitados WHERE espacio_id = ? AND usuario_id = ?",
        (espacio["id"], invitado["id"]),
    ).fetchone()
    if ya_invitado is not None:
        raise HTTPException(status_code=409, detail="El cliente ya está invitado a este espacio")
    invitado_en = ahora()
    try:
        conn.execute(
            "INSERT INTO espacio_invitados (espacio_id, usuario_id, invitado_en) VALUES (?, ?, ?)",
            (espacio["id"], invitado["id"], invitado_en),
        )
    except sqlite3.IntegrityError:
        # Otra petición invitó al mismo cliente entre la comprobación y el INSERT (PK espacio_id + usuario_id).
        conn.rollback()
        raise HTTPException(status_code=409, detail="El cliente ya está invitado a este espacio")
    conn.commit()
    return {
        "id": invitado["id"],
        "nombre": invitado["nombre"],
        "empresa": invitado["empresa"],
        "invitado_en": invitado_en,
    }


@router.delete("/espacios/{espacio_id}/invitados/{usuario_id}", status_code=204)
def quitar_cliente(
    usuario_id: str,
    espacio: sqlite3.Row = Depends(espacio_del_dueno),
    conn: sqlite3.Connection = Depends(db),
):
    """Quita a un cliente de un espacio (abierto o cerrado). Solo el dueño del workspace.

    Sus mensajes se conservan. El acceso al espacio, a su reporte y a sus mensajes se revisa
    contra `espacio_invitados` en cada petición, así que el efecto es inmediato.
    """
    cambio = conn.execute(
        "DELETE FROM espacio_invitados WHERE espacio_id = ? AND usuario_id = ?",
        (espacio["id"], usuario_id),
    )
    if cambio.rowcount == 0:
        conn.rollback()
        raise HTTPException(status_code=404, detail="El cliente no está invitado a este espacio")
    conn.commit()
    return Response(status_code=204)
