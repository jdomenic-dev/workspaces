import type { EspacioDetalle, EspacioResumen, EstatusEspacio, Invitado, Mensaje, Reporte, Usuario, Workspace } from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, usuarioId: string | null, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(init.headers as Record<string, string>) };
  if (usuarioId) headers["X-User-Id"] = usuarioId;
  const resp = await fetch(path, { ...init, headers });
  if (!resp.ok) {
    let detalle = resp.statusText;
    try {
      const cuerpo = await resp.json();
      if (typeof cuerpo?.detail === "string") detalle = cuerpo.detail;
    } catch {
      /* sin cuerpo JSON */
    }
    throw new ApiError(resp.status, detalle);
  }
  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export function mensajeDeError(e: unknown): string {
  return e instanceof ApiError ? e.message : "No se pudo conectar con el servidor";
}

export const api = {
  usuarios: () => request<Usuario[]>("/api/usuarios", null),
  me: (usuarioId: string) => request<Usuario>("/api/me", usuarioId),
  workspace: (usuarioId: string) => request<Workspace>("/api/workspace", usuarioId),
  espacios: (usuarioId: string, estatus: EstatusEspacio) =>
    request<EspacioResumen[]>(`/api/espacios?estatus=${estatus}`, usuarioId),
  espacio: (usuarioId: string, id: string) => request<EspacioDetalle>(`/api/espacios/${encodeURIComponent(id)}`, usuarioId),
  reportes: (usuarioId: string) => request<Reporte[]>("/api/reportes", usuarioId),
  crearEspacio: (usuarioId: string, datos: { nombre: string; reporte_id: string; invitados: string[] }) =>
    request<EspacioResumen>("/api/espacios", usuarioId, { method: "POST", body: JSON.stringify(datos) }),
  mensajes: (usuarioId: string, espacioId: string) =>
    request<Mensaje[]>(`/api/espacios/${encodeURIComponent(espacioId)}/mensajes`, usuarioId),
  enviarMensaje: (usuarioId: string, espacioId: string, texto: string) =>
    request<Mensaje>(`/api/espacios/${encodeURIComponent(espacioId)}/mensajes`, usuarioId, {
      method: "POST",
      body: JSON.stringify({ texto }),
    }),
  cerrarEspacio: (usuarioId: string, espacioId: string) =>
    request<EspacioDetalle>(`/api/espacios/${encodeURIComponent(espacioId)}/cerrar`, usuarioId, { method: "POST" }),
  invitar: (usuarioId: string, espacioId: string, clienteId: string) =>
    request<Invitado>(`/api/espacios/${encodeURIComponent(espacioId)}/invitados`, usuarioId, {
      method: "POST",
      body: JSON.stringify({ usuario_id: clienteId }),
    }),
  quitar: (usuarioId: string, espacioId: string, clienteId: string) =>
    request<void>(
      `/api/espacios/${encodeURIComponent(espacioId)}/invitados/${encodeURIComponent(clienteId)}`,
      usuarioId,
      { method: "DELETE" },
    ),
  reporteHtml: async (usuarioId: string, reporteId: string): Promise<string> => {
    const resp = await fetch(`/api/reportes/${encodeURIComponent(reporteId)}/html`, {
      headers: { "X-User-Id": usuarioId },
    });
    if (!resp.ok) {
      let detalle = resp.statusText;
      try {
        const cuerpo = await resp.json();
        if (typeof cuerpo?.detail === "string") detalle = cuerpo.detail;
      } catch {
        /* sin cuerpo JSON */
      }
      throw new ApiError(resp.status, detalle);
    }
    return await resp.text();
  },
};
