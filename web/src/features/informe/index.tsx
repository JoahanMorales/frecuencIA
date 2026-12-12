import { useCallback, useEffect, useState } from "react";

import {
  generarInforme,
  listarEventos,
  obtenerEdificio,
  useInforme,
  type EventoSismico,
  type Informe,
  type Medicion,
  type RenglonInforme,
} from "../../lib/datos";
import { Boton, ChipEstado, EncabezadoSeccion, InsigniaDato, PageHeader, PageLayout, Superficie, ir } from "../../lib/ui";

// Receta detalle · héroe: el orden de inspección numerado; el aviso de tamizaje arriba, no al pie.
// `#/informe/abierto` usa el evento abierto o, si no hay, el último cerrado; `#/informe/<id>` ese evento.
export const ruta = "/informe/:id";

// IDEA.md §1 «Qué demuestra el prototipo».
const TEXTO_PROTOTIPO =
  "El prototipo demuestra el principio en una estructura a escala excitada a mano. Medir la vibración ambiental de un edificio real con cámaras existentes no está demostrado aquí; es lo que el piloto validaría.";
const TEXTO_UMBRALES = "Los umbrales del semáforo son umbrales de demostración, sin calibrar.";

const FECHA = new Intl.DateTimeFormat("es-MX", {
  timeZone: "America/Mexico_City",
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

function fecha(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : FECHA.format(d).replace(".", "");
}

function hz(valor: number, incertidumbre: number): string {
  return `${valor.toFixed(2)} ± ${incertidumbre.toFixed(2)} Hz`;
}

/** El evento que muestra la pantalla: el pedido por id, o el abierto, o el último cerrado. */
export function elegirEvento(eventos: EventoSismico[], id: string | undefined): EventoSismico | null {
  if (id && id !== "abierto") return eventos.find((e) => e.id === id) ?? null;
  return eventos.find((e) => e.cerrado_en === null) ?? eventos[0] ?? null;
}

/** Cómo se dice el origen de la medición que entró al informe. */
export function textoOrigen(m: Medicion): string {
  if (m.origen === "camara") return `cámara en vivo, ${fecha(m.tomada_en)}`;
  if (m.origen === "archivo") return `medición grabada el ${fecha(m.tomada_en)}`;
  return `medición sintética, ${fecha(m.tomada_en)}`;
}

type Eventos = { estado: "cargando" } | { estado: "error"; error: string } | { estado: "listo"; eventos: EventoSismico[] };

function useEventos(): Eventos & { recargar: () => void } {
  const [valor, setValor] = useState<Eventos>({ estado: "cargando" });
  const [vuelta, setVuelta] = useState(0);
  useEffect(() => {
    let vigente = true;
    setValor({ estado: "cargando" });
    listarEventos()
      .then((eventos) => vigente && setValor({ estado: "listo", eventos }))
      .catch((e: unknown) =>
        vigente && setValor({ estado: "error", error: e instanceof Error && e.message ? e.message : "No se pudo leer la lista de sismos." }),
      );
    return () => {
      vigente = false;
    };
  }, [vuelta]);
  const recargar = useCallback(() => setVuelta((v) => v + 1), []);
  return { ...valor, recargar };
}

/**
 * Origen de la medición de cada renglón: la última aceptada del edificio dentro del evento, la misma que usa el
 * cálculo. Si no se puede leer, el renglón no dice origen (nunca lo inventa).
 */
function useOrigenes(informe: Informe | null): Record<string, string> {
  const [origenes, setOrigenes] = useState<Record<string, string>>({});
  const clave = informe ? `${informe.evento_id}|${informe.generado_en}` : "";
  useEffect(() => {
    if (!informe) return;
    let vigente = true;
    const ids = [...new Set(informe.orden.map((r) => r.edificio_id))];
    Promise.allSettled(ids.map((id) => obtenerEdificio(id))).then((resultados) => {
      if (!vigente) return;
      const nuevos: Record<string, string> = {};
      resultados.forEach((r) => {
        if (r.status !== "fulfilled") return;
        const delEvento = r.value.mediciones.filter((m) => m.aceptada && m.evento_id === informe.evento_id);
        const ultima = delEvento[delEvento.length - 1];
        if (ultima) nuevos[r.value.id] = textoOrigen(ultima);
      });
      setOrigenes(nuevos);
    });
    return () => {
      vigente = false;
    };
    // El informe cambia de identidad con cada lectura; la clave dice si es otro.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave]);
  return origenes;
}

// Hoja carta en blanco y negro: sin navegación ni botones; el estado va en texto y forma.
const ESTILO_IMPRESION = `
@media print {
  @page { size: letter; margin: 12mm; }
  nav, .aviso-tamizaje, .no-print { display: none !important; }
  .informe-hoja { font-size: 10.5pt; }
  .informe-hoja .page-header { padding: 0 0 6px !important; }
  .informe-hoja .page-header h1 { font-size: 26px !important; }
  .informe-hoja .superficie { padding: 10px 12px !important; }
  .informe-hoja p, .informe-hoja li, .informe-hoja span { font-size: 10.5pt !important; }
  .informe-hoja .informe-prioridad { font-size: 26px !important; }
  .informe-hoja .informe-renglon { padding: 6px 0 !important; }
  .informe-hoja .informe-panel { display: grid !important; grid-template-columns: 1fr 1fr; gap: 10px; }
  .informe-hoja, .informe-hoja * { color: black !important; background: transparent !important; } /* design-lint: ok, impresión en blanco y negro */
  .informe-hoja .superficie { border: 1px solid black !important; break-inside: avoid; } /* design-lint: ok, impresión en blanco y negro */
  .informe-hoja .chip-estado { border: 1px solid black !important; } /* design-lint: ok, impresión en blanco y negro */
  .informe-hoja .layout-detalle { display: block !important; padding: 0 !important; }
  .informe-hoja .layout-detalle > * { margin-bottom: 8px; }
}
`;

function Mensaje({ titulo, texto, acciones }: { titulo: string; texto: string; acciones?: React.ReactNode }) {
  return (
    <>
      <PageHeader titulo={titulo} />
      <div style={{ padding: "0 24px" }}>
        <Superficie>
          <p role="status" style={{ margin: "0 0 12px", fontSize: 18 }}>
            {texto}
          </p>
          {acciones}
        </Superficie>
      </div>
    </>
  );
}

export default function PantallaInforme({ params }: { params: Record<string, string> }) {
  const lista = useEventos();
  const evento = lista.estado === "listo" ? elegirEvento(lista.eventos, params.id) : null;

  if (lista.estado === "cargando") return <Mensaje titulo="Informe para Protección Civil" texto="Cargando los sismos registrados…" />;
  if (lista.estado === "error") {
    return (
      <Mensaje
        titulo="Informe para Protección Civil"
        texto={lista.error}
        acciones={
          <Boton variante="primario" onClick={lista.recargar}>
            Reintentar
          </Boton>
        }
      />
    );
  }
  if (!evento) {
    const pidioOtro = params.id && params.id !== "abierto";
    return (
      <Mensaje
        titulo="Informe para Protección Civil"
        texto={
          pidioOtro
            ? "No existe ese sismo. Abra el informe del sismo más reciente desde el centro de mando."
            : "Todavía no hay un sismo registrado. Registre el sismo en el centro de mando y vuelva a tomar el pulso de los edificios; después se genera aquí el informe."
        }
        acciones={
          <Boton variante="secundario" onClick={() => ir("/mapa")}>
            Volver al centro de mando
          </Boton>
        }
      />
    );
  }
  return <InformeDelEvento evento={evento} />;
}

function InformeDelEvento({ evento }: { evento: EventoSismico }) {
  const recurso = useInforme(evento.id);
  const [generando, setGenerando] = useState(false);
  const [errorGenerar, setErrorGenerar] = useState<string | null>(null);
  const informe = recurso.estado === "datos" ? recurso.datos : null;
  const origenes = useOrigenes(informe);

  const generar = () => {
    setGenerando(true);
    setErrorGenerar(null);
    generarInforme(evento.id)
      .then(() => recurso.recargar())
      .catch((e: unknown) => setErrorGenerar(e instanceof Error && e.message ? e.message : "No se pudo generar el informe."))
      .finally(() => setGenerando(false));
  };

  const acciones = (
    <div className="no-print flex flex-wrap items-center gap-2">
      <Boton variante={informe ? "secundario" : "primario"} onClick={generar} disabled={generando}>
        {generando ? "Generando el informe…" : informe ? "Volver a generar" : "Generar informe"}
      </Boton>
      {informe && (
        <Boton variante="primario" onClick={() => window.print()}>
          Imprimir
        </Boton>
      )}
    </div>
  );

  const subtitulo = `${evento.nombre} · ${evento.cerrado_en === null ? "sismo en curso" : `cerrado el ${fecha(evento.cerrado_en)}`}${
    informe ? ` · generado el ${fecha(informe.generado_en)}` : ""
  }`;

  let cuerpo: React.ReactNode;
  if (generando && !informe) {
    cuerpo = <Aviso texto="Generando el informe con el cálculo del semáforo…" />;
  } else if (recurso.estado === "cargando") {
    cuerpo = <Aviso texto="Cargando el informe…" />;
  } else if (recurso.estado === "error") {
    cuerpo = (
      <Aviso
        texto={recurso.error ?? "No se pudo leer el informe."}
        accion={
          <Boton variante="secundario" onClick={recurso.recargar}>
            Reintentar
          </Boton>
        }
      />
    );
  } else if (!informe) {
    cuerpo = <Aviso texto={`Todavía no se ha generado el informe de «${evento.nombre}». Pulse «Generar informe».`} />;
  } else {
    cuerpo = <Hoja informe={informe} origenes={origenes} />;
  }

  return (
    <div className="informe-hoja flex min-h-0 flex-1 flex-col">
      <style>{ESTILO_IMPRESION}</style>
      <PageHeader
        titulo="Informe para Protección Civil"
        subtitulo={subtitulo}
        insignia={
          informe ? (
            <>
              <InsigniaDato texto={informe.redaccion === "claude" ? "Redacción de Claude" : "Redacción por plantilla"} />
              {informe.demo_data && <InsigniaDato texto="Datos de demostración" />}
            </>
          ) : undefined
        }
        acciones={acciones}
      />
      {errorGenerar && (
        <p role="alert" className="no-print" style={{ margin: "0 24px 12px", fontSize: 17, color: "var(--text)" }}>
          {errorGenerar}
        </p>
      )}
      {cuerpo}
    </div>
  );
}

function Aviso({ texto, accion }: { texto: string; accion?: React.ReactNode }) {
  return (
    <div style={{ padding: "0 24px" }}>
      <Superficie>
        <p role="status" style={{ margin: accion ? "0 0 12px" : 0, fontSize: 18 }}>
          {texto}
        </p>
        {accion}
      </Superficie>
    </div>
  );
}

function Hoja({ informe, origenes }: { informe: Informe; origenes: Record<string, string> }) {
  const heroe = (
    <Superficie>
      <p
        role="note"
        aria-label="Aviso de tamizaje del informe"
        style={{ margin: "0 0 12px", fontSize: 17, fontWeight: 600 }}
      >
        {informe.aviso_tamizaje}
      </p>
      <EncabezadoSeccion titulo="Orden de inspección" />
      {informe.orden.length === 0 ? (
        <p style={{ margin: 0, fontSize: 18, color: "var(--text-2)" }}>
          Ningún edificio en la lista de inspección: no hay caídas de frecuencia medidas que la justifiquen.
        </p>
      ) : (
        <ol aria-label="Orden de inspección" className="m-0 flex list-none flex-col p-0">
          {informe.orden.map((r) => (
            <Renglon key={r.edificio_id} r={r} origen={origenes[r.edificio_id]} />
          ))}
        </ol>
      )}
    </Superficie>
  );

  const panel = (
    <div className="informe-panel flex flex-col gap-3">
      <Superficie tam="sm" aria-label="Resumen">
        <EncabezadoSeccion titulo="Resumen" tam="sm" />
        <p style={{ margin: 0, fontSize: 17 }}>{informe.texto}</p>
      </Superficie>
      <Superficie tam="sm" aria-label="Cómo leer este informe">
        <EncabezadoSeccion titulo="Cómo leer este informe" tam="sm" />
        <ul className="m-0 flex flex-col gap-2 p-0" style={{ listStyle: "none", fontSize: 16 }}>
          <li>
            {informe.redaccion === "claude"
              ? "Redacción de Claude: el modelo escribió las frases y el programa puso todas las cifras del cálculo."
              : "Redacción por plantilla: texto fijo con las cifras del cálculo; no intervino ningún modelo."}
          </li>
          <li>{TEXTO_UMBRALES}</li>
          <li>Cada renglón dice si su medición fue en vivo, grabada o sintética.</li>
          <li>{TEXTO_PROTOTIPO}</li>
        </ul>
      </Superficie>
    </div>
  );

  return <PageLayout receta="detalle" heroe={heroe} panel={panel} />;
}

function Renglon({ r, origen }: { r: RenglonInforme; origen?: string }) {
  return (
    <li className="informe-renglon" style={{ display: "grid", gridTemplateColumns: "48px minmax(0,1fr)", gap: 12, padding: "12px 0", borderTop: "1px solid var(--line)" }}>
      <span className="num informe-prioridad" aria-label={`Prioridad ${r.prioridad}`} style={{ fontFamily: "var(--display)", fontSize: 40, lineHeight: 1, color: "var(--accent)" }}>
        {r.prioridad}
      </span>
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span style={{ fontSize: 20, fontWeight: 600 }}>{r.nombre}</span>
          <ChipEstado color={r.color} texto={r.texto} tam="sm" />
          {r.demo_data && <InsigniaDato texto="Datos de demostración" />}
        </div>
        <div className="num flex flex-wrap gap-x-4" style={{ marginTop: 4, fontSize: 17 }}>
          <span title={`Caída respecto a la línea base · incertidumbre ${r.u_pct.toFixed(1)} % · umbrales de demostración, sin calibrar`}>
            <strong style={{ fontWeight: 600 }}>Caída {r.caida_pct.toFixed(1)} %</strong>
          </span>
          <span title="Línea base: mediana entre golpes ± 1 desviación estándar">antes {hz(r.f_base_hz, r.incertidumbre_base_hz)}</span>
          <span title="Última medición aceptada dentro del sismo">después {hz(r.f_actual_hz, r.incertidumbre_actual_hz)}</span>
        </div>
        <p style={{ margin: "4px 0 0", fontSize: 17 }}>{r.porque}</p>
        {origen && <p style={{ margin: "2px 0 0", fontSize: 14, color: "var(--text-2)" }}>Medición después del sismo: {origen}</p>}
      </div>
    </li>
  );
}
