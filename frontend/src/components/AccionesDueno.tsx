import { FormEvent, useEffect, useState } from "react";
import { api, mensajeDeError } from "../api";
import type { EspacioDetalle, Invitado, Usuario } from "../types";

interface Props {
  espacio: EspacioDetalle;
  usuarioId: string;
  onInvitado: (invitado: Invitado) => void;
  onCerrado: (espacio: EspacioDetalle) => void;
}

export default function AccionesDueno({ espacio, usuarioId, onInvitado, onCerrado }: Props) {
  const [clientes, setClientes] = useState<Usuario[]>([]);
  const [seleccionado, setSeleccionado] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    let activo = true;
    api
      .usuarios()
      .then((usuarios) => activo && setClientes(usuarios.filter((u) => u.tipo === "cliente")))
      .catch((e: unknown) => activo && setError(mensajeDeError(e)));
    return () => {
      activo = false;
    };
  }, []);

  const disponibles = clientes.filter((c) => !espacio.invitados.some((i) => i.id === c.id));

  async function invitar(ev: FormEvent) {
    ev.preventDefault();
    if (!seleccionado || ocupado) return;
    setError(null);
    setOcupado(true);
    try {
      const invitado = await api.invitar(usuarioId, espacio.id, seleccionado);
      setSeleccionado("");
      onInvitado(invitado);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  async function cerrar() {
    if (!window.confirm("¿Cerrar este espacio? Ya no se podrán enviar mensajes.")) return;
    setError(null);
    setOcupado(true);
    try {
      onCerrado(await api.cerrarEspacio(usuarioId, espacio.id));
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div style={{ marginTop: 28 }}>
      <div className="seccion">ACCIONES DEL DUEÑO</div>
      <h3>Acciones del dueño</h3>

      <form className="formulario" onSubmit={invitar}>
        <select aria-label="Cliente a invitar" value={seleccionado} onChange={(e) => setSeleccionado(e.target.value)}>
          <option value="">Selecciona un cliente</option>
          {disponibles.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nombre} · {c.empresa}
            </option>
          ))}
        </select>
        <button type="submit" className="btn" style={{ marginTop: 8 }} disabled={!seleccionado || ocupado}>
          Invitar
        </button>
      </form>

      {espacio.estatus === "abierto" && (
        <p>
          <button type="button" className="btn secundario" onClick={cerrar} disabled={ocupado}>
            Cerrar espacio
          </button>
        </p>
      )}

      {error && <p className="error">{error}</p>}
    </div>
  );
}
