import { useEffect, useState, type ReactNode } from "react";

import {
  alRecibir,
  fijarLineaBase,
  medirConNodo,
  useEdificios,
  useEventoAbierto,
  useNodo,
  type Medicion as MedicionDatos,
  type NodoEstado,
  type NodoProgreso,
} from "../../lib/datos";
import { Boton, Grafica, InsigniaDato, PageHeader, PageLayout, Pasos, Superficie, ir } from "../../lib/ui";
import { PasoZonas } from "./PasoZonas";
import { Pulso } from "./pulso/Pulso";
import "./pulso/pulso.css";
import { VibracionEnVivo } from "./VibracionEnVivo";
import { avisosDelNodo, loQueFalta } from "./zonas";

export const ruta = "/medicion";

const DURACION_S = 20;
const MAX_PUNTOS = 900;
const PASOS = ["Zonas", "Medir", "Resultado"];
const ID_GUARDAR = "guardar-linea-base";

const CORREGIR = [
  "Dale cinco golpecitos firmes y deja que oscile sola entre uno y otro.",
  "Revisa que las referencias estén fuera de la plataforma que se mueve.",
  "Acerca luz a la maqueta y no muevas la cámara durante la ventana.",
];

function hora(tiempo: string): string {
  return new Date(tiempo).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", timeZone: "America/Mexico_City" });
}

function fecha(tiempo: string): string {
  return new Date(tiempo).toLocaleString("es-MX", { dateStyle: "medium", timeStyle: "short", timeZone: "America/Mexico_City" });
}

function origenDe(m: MedicionDatos): string {
  if (m.origen === "camara") return "cámara en vivo";
  if (m.origen === "archivo") return `medición grabada el ${fecha(m.tomada_en)}`;
  return "video sintético";
}

/** La fila de cada paso: dónde va el flujo a la izquierda, las acciones del paso a la derecha. */
function FilaPaso({ actual, acciones }: { actual: number; acciones?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <Pasos pasos={PASOS} actual={actual} />
      {acciones && <div className="flex flex-wrap items-center gap-2">{acciones}</div>}
    </div>
  );
}

// Avisos del nodo y errores de una acción: un solo bloque, un renglón por aviso, para que no se encimen.
function Avisos({ avisos, error }: { avisos: string[]; error: string | null }) {
  if (avisos.length === 0 && !error) return null;
  return (
    <div className="pulso-avisos">
      {avisos.length > 0 && (
        <ul className="m-0 flex list-none flex-col gap-1" aria-label="Avisos del nodo">
          {avisos.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

function EstadoVacio({ titulo, children, alReintentar }: { titulo: string; children: ReactNode; alReintentar: () => void }) {
  return (
    <PageLayout
      receta="flujo"
      heroe={
        <Superficie>
          <h2 style={{ margin: 0, fontSize: 24 }}>{titulo}</h2>
          <div style={{ maxWidth: 680, margin: "8px 0 16px" }}>{children}</div>
          <Boton variante="primario" onClick={alReintentar}>
            Volver a intentar
          </Boton>
        </Superficie>
      }
    />
  );
}

// Pantalla «Tomar pulso» (receta flujo): zonas → medir → resultado. Héroe: el espectro crudo contra compensado.
// La ruta no lleva parámetros: las features reciben `params` y esta no los usa.
const Medicion: (props: { params: Record<string, string> }) => ReactNode = () => {
  const nodo = useNodo();
  const edificios = useEdificios();
  const evento = useEventoAbierto();
  const [paso, setPaso] = useState<0 | 1 | null>(null);
  const [edificioId, setEdificioId] = useState("");
  const [esperando, setEsperando] = useState(false);
  const [historia, setHistoria] = useState<NodoProgreso[]>([]);
  const [resultado, setResultado] = useState<MedicionDatos | null>(null);
  const [errorAccion, setErrorAccion] = useState<string | null>(null);
  const [candidata, setCandidata] = useState<MedicionDatos | null>(null);

  const midiendo = esperando || nodo.datos?.midiendo === true || nodo.progreso !== null;
  const edificioDelNodo = nodo.datos?.edificio_id ?? null;

  // Una medición que llega mientras el nodo mide (o del edificio que el nodo midió) es el resultado de esta
  // pantalla. Se decide en el render y no en el oyente: el evento puede llegar antes de que React muestre el
  // estado del nodo que acaba de cargar.
  useEffect(
    () =>
      alRecibir((nombre, datos) => {
        if (nombre === "medicion") setCandidata(datos as MedicionDatos);
      }),
    [],
  );
  useEffect(() => {
    if (!candidata || nodo.estado === "cargando") return; // se decide cuando se sepa qué hace el nodo
    if (midiendo || candidata.edificio_id === edificioDelNodo) {
      setResultado(candidata);
      setEsperando(false);
    }
    setCandidata(null);
  }, [candidata, midiendo, edificioDelNodo, nodo.estado]);

  useEffect(() => {
    const nuevo = nodo.progreso;
    if (!nuevo) return;
    setHistoria((h) => (h.length > 0 && nuevo.t_s < (h.at(-1)?.t_s ?? 0) ? [nuevo] : [...h, nuevo].slice(-MAX_PUNTOS)));
  }, [nodo.progreso]);

  useEffect(() => {
    if (edificioId === "" && nodo.datos?.edificio_id) setEdificioId(nodo.datos.edificio_id);
    else if (edificioId === "" && edificios.datos?.length) setEdificioId(edificios.datos[0].id);
  }, [edificioId, nodo.datos?.edificio_id, edificios.datos]);

  const nombreEdificio = (id: string | null) => edificios.datos?.find((e) => e.id === id)?.nombre ?? "El edificio";
  const conEvento = evento.datos
    ? `La medición se asociará al sismo «${evento.datos.nombre}», abierto a las ${hora(evento.datos.iniciado_en)}`
    : "Sin evento sísmico abierto: la medición queda en el historial del edificio";

  if (nodo.estado === "cargando") {
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo="Buscando el nodo de medición…" />
        <PageLayout receta="flujo" heroe={<Superficie aria-label="Cargando" style={{ height: 360 }}>{null}</Superficie>} />
      </>
    );
  }

  if (nodo.estado !== "datos" || !nodo.datos) {
    const apagado = nodo.estado === "vacio";
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo="La medición necesita el nodo local con su cámara" />
        <EstadoVacio titulo={apagado ? "El nodo local está apagado" : "No se pudo hablar con el nodo"} alReintentar={nodo.recargar}>
          {apagado ? (
            <p style={{ margin: 0 }}>
              Esta pantalla mide con la cámara de esta laptop a través del servidor. Arráncalo con{" "}
              <code className="num">NODO_LOCAL=on</code> en el archivo .env y vuelve a intentar. Mientras tanto, el nodo de campo
              puede enviar mediciones con <code className="num">python -m pulso</code>.
            </p>
          ) : (
            <p style={{ margin: 0 }}>{nodo.error}</p>
          )}
        </EstadoVacio>
      </>
    );
  }

  const estadoNodo = nodo.datos;
  const insigniaFuente =
    estadoNodo.fuente === "archivo" ? (
      <InsigniaDato tam="md" texto={estadoNodo.grabada_en ? `Video grabado el ${fecha(estadoNodo.grabada_en)}` : "Video grabado"} />
    ) : undefined;

  if (!estadoNodo.camara_disponible && estadoNodo.fuente === "camara") {
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo="La medición necesita una cámara" />
        <EstadoVacio titulo="No hay cámara conectada" alReintentar={nodo.recargar}>
          <p style={{ margin: 0 }}>
            Conecta la cámara USB y vuelve a intentar, o arranca el nodo con un video grabado (
            <code className="num">FUENTE_ARCHIVO</code>) para el plan B.
          </p>
          {estadoNodo.ultimo_error && <p style={{ margin: "8px 0 0" }}>{estadoNodo.ultimo_error}</p>}
        </EstadoVacio>
      </>
    );
  }

  const avisos = <Avisos avisos={avisosDelNodo(estadoNodo)} error={errorAccion} />;

  if (resultado) {
    const enEvento = resultado.evento_id !== null;
    const sismo = enEvento
      ? ` · asociada al sismo ${evento.datos && evento.datos.id === resultado.evento_id ? `«${evento.datos.nombre}»` : "registrado"}`
      : "";
    return (
      <>
        <PageHeader
          titulo="Tomar pulso"
          subtitulo={`${nombreEdificio(resultado.edificio_id)} · ${origenDe(resultado)}${sismo}`}
          insignia={resultado.demo_data ? <InsigniaDato tam="md" texto="Dato sintético" /> : insigniaFuente}
        />
        <PasoResultado
          medicion={resultado}
          enSismo={enEvento || evento.datos !== null}
          alMedirOtra={() => {
            setResultado(null);
            setHistoria([]);
            setPaso(1);
          }}
        />
      </>
    );
  }

  const zonasListas = loQueFalta(estadoNodo.zonas) === null;
  if (!midiendo && (paso ?? (zonasListas ? 1 : 0)) === 0) {
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo="Marca los pisos y las referencias sobre el cuadro de la cámara" insignia={insigniaFuente} />
        <PasoZonas
          nodo={estadoNodo}
          fila={(acciones) => <FilaPaso actual={0} acciones={acciones} />}
          avisos={avisos}
          alContinuar={() => {
            setPaso(1);
            nodo.recargar();
          }}
        />
      </>
    );
  }

  const tomarPulso = async () => {
    setErrorAccion(null);
    setHistoria([]);
    setEsperando(true);
    try {
      await medirConNodo({ edificio_id: edificioId, duracion_s: DURACION_S });
    } catch (error) {
      setEsperando(false);
      setErrorAccion(error instanceof Error ? error.message : "No se pudo iniciar la medición.");
    }
  };

  return (
    <>
      <PageHeader titulo="Tomar pulso" subtitulo={conEvento} insignia={insigniaFuente} />
      <PasoMedir
        nodo={estadoNodo}
        edificios={edificios.datos ?? []}
        edificioId={edificioId}
        alElegir={setEdificioId}
        midiendo={midiendo}
        nombre={nombreEdificio(estadoNodo.edificio_id ?? edificioId)}
        progreso={nodo.progreso}
        historia={historia}
        avisos={avisos}
        alMedir={tomarPulso}
        alCambiarZonas={() => setPaso(0)}
      />
    </>
  );
};

export default Medicion;

function PasoMedir({
  nodo,
  edificios,
  edificioId,
  alElegir,
  midiendo,
  nombre,
  progreso,
  historia,
  avisos,
  alMedir,
  alCambiarZonas,
}: {
  nodo: NodoEstado;
  edificios: { id: string; nombre: string }[];
  edificioId: string;
  alElegir: (id: string) => void;
  midiendo: boolean;
  nombre: string;
  progreso: NodoProgreso | null;
  historia: NodoProgreso[];
  avisos: ReactNode;
  alMedir: () => void;
  alCambiarZonas: () => void;
}) {
  const falta = loQueFalta(nodo.zonas);
  const golpes = progreso?.golpes_detectados ?? 0;
  return (
    <PageLayout
      receta="flujo"
      heroe={
        midiendo || edificioId === "" ? (
          <Superficie>
            <Grafica
              titulo="Vibración de cada piso"
              ejes="Tiempo (s) · desplazamiento horizontal (px)"
              origen="Seguimiento de puntos por cámara, en vivo"
              series={[
                { nombre: "Piso más alto", estilo: "accent" },
                { nombre: "Pisos de abajo", estilo: "texto" },
              ]}
              alto={200}
            >
              {historia.length > 0 ? (
                <VibracionEnVivo historia={historia} duracionS={DURACION_S} />
              ) : (
                <p style={{ margin: 0, color: "var(--text-2)" }}>
                  {midiendo ? "Esperando los primeros cuadros de la cámara…" : "Todavía no hay edificios: registra uno en el centro de mando para tomarle el pulso."}
                </p>
              )}
            </Grafica>
          </Superficie>
        ) : (
          <Pulso edificioId={edificioId} />
        )
      }
    >
      <FilaPaso
        actual={1}
        acciones={
          <>
            <label className="flex flex-wrap items-center gap-x-3 gap-y-1" style={{ fontSize: 16, minWidth: 0 }}>
              Edificio
              <select
                value={edificioId}
                disabled={midiendo}
                onChange={(e) => alElegir(e.target.value)}
                className="pulso-select"
              >
                {edificios.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.nombre}
                  </option>
                ))}
              </select>
            </label>
            <Boton variante="fantasma" disabled={midiendo} onClick={alCambiarZonas}>
              Cambiar zonas
            </Boton>
            <Boton variante="primario" disabled={midiendo || edificioId === "" || falta !== null} onClick={alMedir}>
              Tomar pulso
            </Boton>
          </>
        }
      />
      {avisos}
      {midiendo ? (
        <Superficie tam="sm">
          <div className="flex flex-wrap items-center gap-x-8 gap-y-3">
            <p role="status" style={{ margin: 0, fontWeight: 600 }}>
              Midiendo · {nombre}
            </p>
            <span className="num" style={{ fontSize: 32, fontWeight: 600, lineHeight: 1 }}>
              Quedan {Math.ceil(progreso?.restante_s ?? DURACION_S)} s
            </span>
            <span className="num" style={{ fontSize: 20 }}>
              {golpes === 1 ? "1 golpe detectado" : `${golpes} golpes detectados`}
            </span>
          </div>
        </Superficie>
      ) : (
        <p style={{ margin: 0, fontWeight: falta ? 600 : 400 }}>
          {falta
            ? `${falta}: vuelve al paso de zonas.`
            : `Dale cinco golpecitos y deja que oscile sola entre uno y otro (vibración libre). La ventana dura ${DURACION_S} s.`}
        </p>
      )}
    </PageLayout>
  );
}

// Con un sismo abierto, guardar como línea base borra la comparación con el estado sano: deja de ser la acción
// principal y pide confirmar (un clic por error en plena demo no debe reemplazarla).
function PasoResultado({
  medicion,
  enSismo,
  alMedirOtra,
}: {
  medicion: MedicionDatos;
  enSismo: boolean;
  alMedirOtra: () => void;
}) {
  const [guardada, setGuardada] = useState(false);
  const [confirmar, setConfirmar] = useState(false);
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const f0 = medicion.f0_hz;
  const inc = medicion.incertidumbre_hz;
  // Al cerrar la confirmación el foco vuelve al botón que la abrió: no se queda en el vacío.
  const cerrarConfirmacion = () => {
    setConfirmar(false);
    document.getElementById(ID_GUARDAR)?.focus();
  };
  // Escape la cierra también si el foco salió de ella.
  useEffect(() => {
    if (!confirmar) return;
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setConfirmar(false);
      document.getElementById(ID_GUARDAR)?.focus();
    };
    document.addEventListener("keydown", alTeclear);
    return () => document.removeEventListener("keydown", alTeclear);
  }, [confirmar]);
  const guardarBase = async () => {
    setErrorGuardar(null);
    try {
      await fijarLineaBase(medicion.edificio_id, medicion.id);
      setGuardada(true);
      setConfirmar(false);
      document.getElementById(ID_GUARDAR)?.focus();
    } catch (error) {
      setErrorGuardar(error instanceof Error ? error.message : "No se pudo guardar como línea base.");
    }
  };
  return (
    <PageLayout
      receta="flujo"
      heroe={
        <>
          <Pulso edificioId={medicion.edificio_id} medicionId={medicion.id} />
          <Superficie tam="sm" aria-label="Datos de la medición">
            <dl className="pulso-medidas pulso-medidas-4">
              <Dato
                etiqueta="Frecuencia natural"
                valor={f0 === null || inc === null ? null : `${f0.toFixed(2)} ± ${inc.toFixed(2)} Hz`}
                origen="Mediana entre golpes; ± 1 sigma"
              />
              <Dato etiqueta="Calidad" valor={medicion.calidad === null ? null : medicion.calidad.toFixed(2)} origen="Prominencia del pico y puntos seguidos" />
              <Dato etiqueta="Golpes válidos" valor={String(medicion.golpes_validos)} origen="Detectados por umbral de amplitud" />
              <Dato etiqueta="Cuadros por segundo" valor={medicion.fps_real.toFixed(1)} origen="Medidos, no nominales" />
            </dl>
          </Superficie>
        </>
      }
    >
      <FilaPaso
        actual={2}
        acciones={
          <>
            <Boton variante={medicion.aceptada && enSismo ? "primario" : "secundario"} onClick={() => ir("/mapa")}>
              Ver en el mapa
            </Boton>
            {medicion.aceptada && enSismo ? (
              <>
                <Boton variante="fantasma" onClick={alMedirOtra}>
                  Medir otra vez
                </Boton>
                <Boton id={ID_GUARDAR} variante="fantasma" disabled={guardada} aria-expanded={confirmar} onClick={() => setConfirmar(true)}>
                  {guardada ? "Guardada como línea base" : "Guardar como línea base"}
                </Boton>
              </>
            ) : medicion.aceptada ? (
              <>
                <Boton variante="fantasma" onClick={alMedirOtra}>
                  Medir otra vez
                </Boton>
                <Boton variante="primario" disabled={guardada} onClick={guardarBase}>
                  {guardada ? "Guardada como línea base" : "Guardar como línea base"}
                </Boton>
              </>
            ) : (
              <Boton variante="primario" onClick={alMedirOtra}>
                Medir otra vez
              </Boton>
            )}
          </>
        }
      />
      {confirmar && (
        <Superficie tam="sm" aria-label="Confirmar línea base">
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
            <p role="alert" className="m-0" style={{ flex: "1 1 320px" }}>
              Hay un sismo abierto. Si guardas esta medición como línea base, se pierde la comparación de este edificio con
              su estado sano.
            </p>
            <div className="flex flex-wrap gap-3">
              <Boton variante="fantasma" autoFocus onClick={cerrarConfirmacion}>
                Cancelar
              </Boton>
              <Boton variante="secundario" onClick={guardarBase}>
                Sí, reemplazar la línea base
              </Boton>
            </div>
          </div>
        </Superficie>
      )}
      <Avisos avisos={[]} error={errorGuardar} />
      {!medicion.aceptada && (
        <Superficie tam="sm" aria-label="Medición rechazada">
          <h2 style={{ margin: 0, fontSize: 20 }}>Medición rechazada</h2>
          <p style={{ margin: "2px 0 0" }}>{medicion.motivo_rechazo}</p>
          <p style={{ margin: "2px 0 0", color: "var(--text-2)" }}>
            <strong style={{ color: "var(--text)" }}>Cómo corregirla:</strong> {CORREGIR.join(" ")}
          </p>
        </Superficie>
      )}
    </PageLayout>
  );
}

function Dato({ etiqueta, valor, origen }: { etiqueta: string; valor: string | null; origen: string }) {
  return (
    <div className="pulso-medida">
      <dt>{etiqueta}</dt>
      <dd className="num">{valor ?? "no medido"}</dd>
      <dd className="pulso-nota">{origen}</dd>
    </div>
  );
}
