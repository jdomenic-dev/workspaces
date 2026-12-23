import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, mensajeDeError } from "../api";
import type { Mensaje } from "../types";

interface Props {
  espacioId: string;
  usuarioId: string;
  cerrado: boolean;
}

const formatoHora = new Intl.DateTimeFormat("es-MX", { hour: "2-digit", minute: "2-digit", hour12: false });

// Une la lista actual con nuevos mensajes sin duplicar ids; el orden es por fecha de envío.
function unir(actuales: Mensaje[], nuevos: Mensaje[]): Mensaje[] {
  const porId = new Map<string, Mensaje>();
  for (const m of [...actuales, ...nuevos]) porId.set(m.id, m);
  return [...porId.values()].sort((a, b) => new Date(a.enviado_en).getTime() - new Date(b.enviado_en).getTime());
}

export default function Mensajes({ espacioId, usuarioId, cerrado }: Props) {
  const [mensajes, setMensajes] = useState<Mensaje[] | null>(null);
  const [errorCarga, setErrorCarga] = useState<string | null>(null);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [errorEnvio, setErrorEnvio] = useState<string | null>(null);
  const vigente = useRef(0);
  const lista = useRef<HTMLDivElement>(null);
  // Se sigue a los mensajes nuevos solo si el lector ya estaba al final de la lista.
  const alFinal = useRef(true);

  const cargar = useCallback(() => {
    const turno = vigente.current;
    api
      .mensajes(usuarioId, espacioId)
      .then((lista) => {
        if (turno !== vigente.current) return;
        setMensajes((prev) => unir(prev ?? [], lista));
        setErrorCarga(null);
      })
      .catch((e: unknown) => {
        if (turno !== vigente.current) return;
        setErrorCarga(mensajeDeError(e));
      });
  }, [usuarioId, espacioId]);

  useEffect(() => {
    vigente.current += 1;
    alFinal.current = true;
    setMensajes(null);
    setErrorCarga(null);
    setErrorEnvio(null);
    cargar();
    const intervalo = setInterval(cargar, 10000);
    return () => {
      vigente.current += 1;
      clearInterval(intervalo);
    };
  }, [cargar]);

  useEffect(() => {
    const el = lista.current;
    if (el && alFinal.current) el.scrollTop = el.scrollHeight;
  }, [mensajes]);

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const limpio = texto.trim();
    if (!limpio || enviando) return;
    const turno = vigente.current;
    setEnviando(true);
    setErrorEnvio(null);
    try {
      const nuevo = await api.enviarMensaje(usuarioId, espacioId, limpio);
      if (turno !== vigente.current) return;
      alFinal.current = true;
      setMensajes((prev) => unir(prev ?? [], [nuevo]));
      setTexto("");
    } catch (e) {
      if (turno === vigente.current) setErrorEnvio(mensajeDeError(e));
    } finally {
      if (turno === vigente.current) setEnviando(false);
    }
  }

  return (
    <>
      <h3>Mensajes</h3>

      {mensajes === null && !errorCarga && <p className="cargando">Cargando mensajes...</p>}
      {mensajes !== null && mensajes.length === 0 && (
        <p className="vacio">Todavía no hay mensajes en este espacio.</p>
      )}
      {mensajes !== null && mensajes.length > 0 && (
        <div
          ref={lista}
          role="log"
          aria-label="Lista de mensajes"
          onScroll={(e) => {
            const el = e.currentTarget;
            alFinal.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
          }}
          style={{ maxHeight: 320, overflowY: "auto" }}
        >
          {mensajes.map((m) => (
            <div
              key={m.id}
              style={{ textAlign: m.autor.id === usuarioId ? "right" : "left", padding: "8px 0", borderTop: "1px solid var(--borde)", fontSize: 14 }}
            >
              <b>{m.autor.nombre}</b> · {m.autor.empresa} · {formatoHora.format(new Date(m.enviado_en))}
              <div style={{ overflowWrap: "anywhere" }}>{m.texto}</div>
            </div>
          ))}
        </div>
      )}
      {errorCarga && (
        <>
          <p className="error">{errorCarga}</p>
          <button type="button" className="btn secundario" onClick={cargar}>
            Reintentar
          </button>
        </>
      )}

      {cerrado ? (
        <p className="vacio">Este espacio está cerrado. Ya no se pueden enviar mensajes.</p>
      ) : (
        <form className="formulario" onSubmit={enviar}>
          <input
            type="text"
            aria-label="Escribe un mensaje"
            placeholder="Escribe un mensaje"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
          />
          <button type="submit" className="btn" style={{ marginTop: 8 }} disabled={texto.trim() === "" || enviando}>
            Enviar
          </button>
          {errorEnvio && <p className="error">{errorEnvio}</p>}
        </form>
      )}
    </>
  );
}
