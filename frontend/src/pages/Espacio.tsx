import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, mensajeDeError } from "../api";
import AccionesDueno from "../components/AccionesDueno";
import Mensajes from "../components/Mensajes";
import { useSesion } from "../App";
import type { EspacioDetalle, Invitado } from "../types";

export default function Espacio() {
  const { id } = useParams<{ id: string }>();
  const { usuario } = useSesion();
  const usuarioId = usuario!.id;

  const [espacio, setEspacio] = useState<EspacioDetalle | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<{ status: number; mensaje: string } | null>(null);

  useEffect(() => {
    if (!id) return;
    setCargando(true);
    setError(null);
    api
      .espacio(usuarioId, id)
      .then(setEspacio)
      .catch((e: unknown) => {
        if (e instanceof ApiError) setError({ status: e.status, mensaje: e.message });
        else setError({ status: 0, mensaje: "No se pudo cargar el espacio" });
      })
      .finally(() => setCargando(false));
  }, [id, usuarioId]);

  const [htmlReporte, setHtmlReporte] = useState<string | null>(null);
  const [errorReporte, setErrorReporte] = useState<string | null>(null);
  const reporteId = espacio?.reporte?.id;

  useEffect(() => {
    setHtmlReporte(null);
    setErrorReporte(null);
    if (!reporteId) return;
    let activo = true;
    api
      .reporteHtml(usuarioId, reporteId)
      .then((html) => activo && setHtmlReporte(html))
      .catch((e: unknown) => {
        if (activo) setErrorReporte(e instanceof Error ? e.message : "No se pudo cargar el reporte");
      });
    return () => {
      activo = false;
    };
  }, [reporteId, usuarioId]);

  const [errorQuitar, setErrorQuitar] = useState<string | null>(null);

  async function quitar(invitado: Invitado) {
    if (!espacio || !window.confirm(`¿Quitar a ${invitado.nombre} del espacio?`)) return;
    setErrorQuitar(null);
    try {
      await api.quitar(usuarioId, espacio.id, invitado.id);
      setEspacio((prev) => (prev ? { ...prev, invitados: prev.invitados.filter((i) => i.id !== invitado.id) } : prev));
    } catch (e) {
      setErrorQuitar(mensajeDeError(e));
    }
  }

  const volver = usuario!.tipo === "dueno" ? "/workspace" : "/espacios";

  if (cargando) return <p className="cargando">Cargando el espacio...</p>;
  if (error) {
    return (
      <div className="tarjeta">
        <h3>{error.status === 403 ? "No tienes acceso a este espacio" : error.mensaje}</h3>
        <Link to={volver} className="btn secundario">
          Volver
        </Link>
      </div>
    );
  }
  if (!espacio) return null;

  const esDueno = usuario!.tipo === "dueno" && usuario!.id === espacio.dueno.id;

  return (
    <>
      <div className="hero compacto">
        <div>
          <div className="kicker">ESPACIO · {espacio.estatus.toUpperCase()}</div>
          <h1>{espacio.nombre}</h1>
          <p>
            {espacio.dueno.empresa} con{" "}
            {espacio.invitados.length > 0 ? espacio.invitados.map((i) => i.empresa).join(", ") : "sin invitados"}
          </p>
        </div>
        <Link to={volver} className="btn secundario">
          Volver
        </Link>
      </div>

      <div className="espacio">
        <section className="tarjeta reporte">
          <div className="seccion">REPORTE</div>
          <h3>{espacio.reporte?.titulo ?? "Sin reporte"}</h3>
          {espacio.reporte && errorReporte && <p className="error">{errorReporte}</p>}
          {espacio.reporte && !errorReporte && htmlReporte === null && (
            <p className="cargando">Cargando reporte...</p>
          )}
          {espacio.reporte && htmlReporte !== null && (
            <iframe title={espacio.reporte.titulo} srcDoc={htmlReporte} sandbox="" />
          )}
        </section>

        <aside className="tarjeta conversacion">
          <div className="seccion">CONVERSACIÓN</div>
          <h3>Participantes</h3>
          <ul className="participantes">
            <li>
              <b>{espacio.dueno.nombre}</b> · {espacio.dueno.empresa} · dueño
            </li>
            {espacio.invitados.map((i) => (
              <li key={i.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>
                  <b>{i.nombre}</b> · {i.empresa}
                </span>
                {esDueno && (
                  <button type="button" className="btn secundario" onClick={() => quitar(i)}>
                    Quitar
                  </button>
                )}
              </li>
            ))}
          </ul>
          {errorQuitar && <p className="error">{errorQuitar}</p>}

          <Mensajes espacioId={espacio.id} usuarioId={usuarioId} cerrado={espacio.estatus === "cerrado"} />

          {esDueno && (
            <AccionesDueno
              espacio={espacio}
              usuarioId={usuarioId}
              onInvitado={(i) => setEspacio((prev) => (prev ? { ...prev, invitados: [...prev.invitados, i] } : prev))}
              onCerrado={setEspacio}
            />
          )}
        </aside>
      </div>
    </>
  );
}
