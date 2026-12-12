import { useEffect, useRef, useState, type ReactNode } from "react";

import {
  alRecibir,
  fijarLineaBase,
  medirConNodo,
  useEdificios,
  useEventoAbierto,
  useNodo,
  type EventoSismico,
  type Medicion as MedicionDatos,
  type NodoEstado,
  type NodoProgreso,
} from "../../lib/datos";
import { Boton, Grafica, InsigniaDato, PageHeader, PageLayout, Pasos, Stat, Superficie, ir } from "../../lib/ui";
import { CurvasEspectro } from "./CurvasEspectro";
import { PasoZonas } from "./PasoZonas";
import { VibracionEnVivo } from "./VibracionEnVivo";
import { avisosDelNodo, loQueFalta } from "./zonas";

export const ruta = "/medicion";

const DURACION_S = 20;
const MAX_PUNTOS = 900;
const PASOS = ["Zonas", "Medir", "Resultado"];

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

  const midiendo = esperando || nodo.datos?.midiendo === true || nodo.progreso !== null;

  // Una medición que llega mientras el nodo mide es el resultado de esta pantalla.
  const midiendoRef = useRef(midiendo);
  midiendoRef.current = midiendo;
  useEffect(
    () =>
      alRecibir((nombre, datos) => {
        if (nombre !== "medicion" || !midiendoRef.current) return;
        setResultado(datos as MedicionDatos);
        setEsperando(false);
      }),
    [],
  );

  useEffect(() => {
    const nuevo = nodo.progreso;
    if (!nuevo) return;
    setHistoria((h) => (h.length > 0 && nuevo.t_s < (h.at(-1)?.t_s ?? 0) ? [nuevo] : [...h, nuevo].slice(-MAX_PUNTOS)));
  }, [nodo.progreso]);

  useEffect(() => {
    if (edificioId === "" && nodo.datos?.edificio_id) setEdificioId(nodo.datos.edificio_id);
    else if (edificioId === "" && edificios.datos?.length) setEdificioId(edificios.datos[0].id);
  }, [edificioId, nodo.datos?.edificio_id, edificios.datos]);

  const subtitulo = evento.datos
    ? `La medición se asociará al sismo «${evento.datos.nombre}», abierto a las ${hora(evento.datos.iniciado_en)}`
    : "Sin evento sísmico abierto: la medición queda en el historial del edificio";

  if (nodo.estado === "cargando") {
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo={subtitulo} />
        <PageLayout receta="flujo" heroe={<Superficie aria-label="Cargando" style={{ height: 320 }}><p style={{ margin: 0, color: "var(--text-2)" }}>Buscando el nodo de medición…</p></Superficie>} />
      </>
    );
  }

  if (nodo.estado !== "datos" || !nodo.datos) {
    const apagado = nodo.estado === "vacio";
    return (
      <>
        <PageHeader titulo="Tomar pulso" subtitulo={subtitulo} />
        <PageLayout
          receta="flujo"
          heroe={
            <Superficie>
              <h2 style={{ margin: 0, fontSize: 24 }}>{apagado ? "El nodo local está apagado" : "No se pudo hablar con el nodo"}</h2>
              {apagado ? (
                <p style={{ maxWidth: 680 }}>
                  Esta pantalla mide con la cámara de esta laptop a través del servidor. Arráncalo con{" "}
                  <code className="num">NODO_LOCAL=on</code> en el archivo .env y vuelve a intentar. Mientras tanto, el nodo de
                  campo puede enviar mediciones con <code className="num">python -m pulso</code>.
                </p>
              ) : (
                <p style={{ maxWidth: 680 }}>{nodo.error}</p>
              )}
              <Boton variante="primario" onClick={nodo.recargar}>
                Volver a intentar
              </Boton>
            </Superficie>
          }
        />
      </>
    );
  }

  const estadoNodo = nodo.datos;
  const sinCamara = !estadoNodo.camara_disponible && estadoNodo.fuente === "camara";
  const zonasListas = loQueFalta(estadoNodo.zonas) === null;
  const actual = resultado ? 2 : midiendo ? 1 : (paso ?? (zonasListas ? 1 : 0));
  const avisos = avisosDelNodo(estadoNodo);
  const insignia =
    estadoNodo.fuente === "archivo" ? (
      <InsigniaDato texto={estadoNodo.grabada_en ? `Video grabado el ${fecha(estadoNodo.grabada_en)}` : "Video grabado"} />
    ) : undefined;

  const tomarPulso = async () => {
    setErrorAccion(null);
    setResultado(null);
    setHistoria([]);
    setEsperando(true);
    try {
      await medirConNodo({ edificio_id: edificioId, duracion_s: DURACION_S });
    } catch (error) {
      setEsperando(false);
      setErrorAccion(error instanceof Error ? error.message : "No se pudo iniciar la medición.");
    }
  };

  const nombreEdificio = (id: string | null) => edificios.datos?.find((e) => e.id === id)?.nombre ?? "el edificio";

  let contenido;
  let heroe;
  if (sinCamara) {
    heroe = (
      <Superficie>
        <h2 style={{ margin: 0, fontSize: 24 }}>No hay cámara conectada</h2>
        <p style={{ maxWidth: 680 }}>
          Conecta la cámara USB y vuelve a intentar, o arranca el nodo con un video grabado (
          <code className="num">FUENTE_ARCHIVO</code>) para el plan B.
        </p>
        {estadoNodo.ultimo_error && <p>{estadoNodo.ultimo_error}</p>}
        <Boton variante="primario" onClick={nodo.recargar}>
          Volver a intentar
        </Boton>
      </Superficie>
    );
  } else if (actual === 0) {
    heroe = (
      <Superficie>
        <PasoZonas
          nodo={estadoNodo}
          alContinuar={() => {
            setPaso(1);
            nodo.recargar();
          }}
        />
      </Superficie>
    );
  } else if (actual === 1) {
    contenido = (
      <PasoMedir
        nodo={estadoNodo}
        edificios={edificios.datos ?? []}
        edificioId={edificioId}
        alElegir={setEdificioId}
        midiendo={midiendo}
        nombre={nombreEdificio(estadoNodo.edificio_id ?? edificioId)}
        progreso={nodo.progreso}
        alMedir={tomarPulso}
        alCambiarZonas={() => setPaso(0)}
      />
    );
    heroe = (
      <Superficie>
        <Grafica
          titulo="Vibración de cada piso"
          ejes="Tiempo (s) · desplazamiento horizontal (px)"
          origen={midiendo ? "Seguimiento de puntos por cámara, en vivo" : "Aparece al tomar el pulso"}
          series={[
            { nombre: "Piso más alto", estilo: "accent" },
            { nombre: "Pisos de abajo", estilo: "texto" },
          ]}
          alto={240}
        >
          {historia.length > 0 ? (
            <VibracionEnVivo historia={historia} duracionS={DURACION_S} />
          ) : (
            <p style={{ margin: 0, color: "var(--text-2)" }}>
              {midiendo ? "Esperando los primeros cuadros de la cámara…" : "Elige el edificio y toma el pulso: aquí se ve cómo oscila cada piso."}
            </p>
          )}
        </Grafica>
      </Superficie>
    );
  } else if (resultado) {
    contenido = (
      <PasoResultado
        medicion={resultado}
        evento={evento.datos}
        nombre={nombreEdificio(resultado.edificio_id)}
        alMedirOtra={() => {
          setResultado(null);
          setHistoria([]);
          setPaso(1);
        }}
      />
    );
    heroe = <EspectroDe medicion={resultado} />;
  }

  return (
    <>
      <PageHeader titulo="Tomar pulso" subtitulo={subtitulo} insignia={insignia} />
      <PageLayout receta="flujo" heroe={heroe}>
        <Pasos pasos={PASOS} actual={actual} />
        {avisos.length > 0 && !resultado && (
          <ul className="m-0 flex list-none flex-col gap-1 p-0" aria-label="Avisos del nodo" style={{ fontWeight: 600 }}>
            {avisos.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        )}
        {errorAccion && (
          <p role="alert" style={{ margin: 0, fontWeight: 600 }}>
            {errorAccion}
          </p>
        )}
        {contenido}
      </PageLayout>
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
  alMedir: () => void;
  alCambiarZonas: () => void;
}) {
  const falta = loQueFalta(nodo.zonas);
  const golpes = progreso?.golpes_detectados ?? 0;
  return (
    <Superficie tam="sm">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <label className="flex min-w-[260px] flex-col gap-1" style={{ fontSize: 16 }}>
          Edificio
          <select
            value={edificioId}
            disabled={midiendo}
            onChange={(e) => alElegir(e.target.value)}
            style={{ height: 48, fontSize: 17, fontFamily: "var(--body)", padding: "0 12px", borderRadius: "var(--radius-sm)", border: "1px solid var(--line)", background: "var(--surface)", color: "var(--text)" }}
          >
            {edificios.map((e) => (
              <option key={e.id} value={e.id}>
                {e.nombre}
              </option>
            ))}
          </select>
        </label>
        {midiendo ? (
          <div className="flex flex-wrap items-baseline gap-6">
            <p role="status" style={{ margin: 0, fontWeight: 600 }}>
              Midiendo · {nombre}
            </p>
            <span className="num" style={{ fontSize: 32, fontWeight: 600 }}>
              Quedan {Math.ceil(progreso?.restante_s ?? DURACION_S)} s
            </span>
            <span className="num" style={{ fontSize: 20 }}>
              {golpes === 1 ? "1 golpe detectado" : `${golpes} golpes detectados`}
            </span>
          </div>
        ) : (
          <p style={{ margin: 0, maxWidth: 460 }}>
            Dale cinco golpecitos y deja que oscile sola entre uno y otro (vibración libre). La ventana dura {DURACION_S} s.
          </p>
        )}
        <div className="flex flex-wrap gap-2">
          <Boton variante="fantasma" disabled={midiendo} onClick={alCambiarZonas}>
            Cambiar zonas
          </Boton>
          <Boton variante="primario" disabled={midiendo || edificioId === "" || falta !== null} onClick={alMedir}>
            Tomar pulso
          </Boton>
        </div>
      </div>
      {falta && !midiendo && <p style={{ margin: "8px 0 0", fontWeight: 600 }}>{falta}: vuelve al paso de zonas.</p>}
    </Superficie>
  );
}

function PasoResultado({
  medicion,
  evento,
  nombre,
  alMedirOtra,
}: {
  medicion: MedicionDatos;
  evento: EventoSismico | null;
  nombre: string;
  alMedirOtra: () => void;
}) {
  const [guardada, setGuardada] = useState(false);
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const f0 = medicion.f0_hz;
  const inc = medicion.incertidumbre_hz;
  const enEvento = medicion.evento_id !== null;
  const guardarBase = async () => {
    setErrorGuardar(null);
    try {
      await fijarLineaBase(medicion.edificio_id, medicion.id);
      setGuardada(true);
    } catch (error) {
      setErrorGuardar(error instanceof Error ? error.message : "No se pudo guardar como línea base.");
    }
  };
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p style={{ margin: 0 }}>
          {nombre} · {origenDe(medicion)}
          {enEvento && ` · asociada al sismo ${evento && evento.id === medicion.evento_id ? `«${evento.nombre}»` : "registrado"}`}
          {medicion.demo_data && (
            <>
              {" "}
              <InsigniaDato texto="Dato sintético" />
            </>
          )}
        </p>
        <div className="flex flex-wrap gap-2">
          <Boton variante="secundario" onClick={() => ir("/mapa")}>
            Ver en el mapa
          </Boton>
          {medicion.aceptada ? (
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
        </div>
      </div>
      {errorGuardar && (
        <p role="alert" style={{ margin: 0, fontWeight: 600 }}>
          {errorGuardar}
        </p>
      )}
      {!medicion.aceptada && (
        <Superficie tam="sm" aria-label="Medición rechazada">
          <h2 style={{ margin: 0, fontSize: 20 }}>Medición rechazada</h2>
          <p style={{ margin: "4px 0" }}>{medicion.motivo_rechazo}</p>
          <p style={{ margin: "4px 0 0", fontWeight: 600 }}>Cómo corregirla:</p>
          <ul style={{ margin: 0, paddingLeft: 20 }}>
            {CORREGIR.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </Superficie>
      )}
      <Superficie tam="sm">
        <div className="grid gap-4 sm:grid-cols-4">
          <Stat
            etiqueta="Frecuencia natural"
            valor={f0 === null || inc === null ? null : `${f0.toFixed(2)} ± ${inc.toFixed(2)}`}
            unidad="Hz"
            origen="Mediana entre golpes; ± 1 sigma"
          />
          <Stat etiqueta="Calidad" valor={medicion.calidad === null ? null : medicion.calidad.toFixed(2)} origen="Prominencia del pico y puntos seguidos" />
          <Stat etiqueta="Golpes válidos" valor={String(medicion.golpes_validos)} origen="Detectados por umbral de amplitud" />
          <Stat etiqueta="Cuadros por segundo" valor={medicion.fps_real.toFixed(1)} origen="Medidos, no nominales" />
        </div>
      </Superficie>
    </>
  );
}

function EspectroDe({ medicion }: { medicion: MedicionDatos }) {
  const espectro = medicion.espectro;
  const picos: { f: number; rotulo: string; estilo: "accent" | "texto"; fila: 0 | 1 }[] = [];
  if (medicion.f0_hz !== null) picos.push({ f: medicion.f0_hz, rotulo: `${medicion.f0_hz.toFixed(2)} Hz`, estilo: "accent", fila: 0 });
  const cruda = medicion.f0_cruda_hz;
  if (cruda !== null && (medicion.f0_hz === null || Math.abs(cruda - medicion.f0_hz) > 0.3)) {
    picos.push({ f: cruda, rotulo: `${cruda.toFixed(1)} Hz · cámara`, estilo: "texto", fila: medicion.f0_hz === null ? 0 : 1 });
  }
  return (
    <Superficie>
      <Grafica
        titulo="Espectro de vibración"
        ejes="Frecuencia (Hz) · potencia normalizada"
        origen={`Seguimiento de puntos por cámara, ${medicion.golpes_validos} golpes, ventana de ${Math.round(medicion.duracion_s)} s`}
        series={[
          { nombre: "Compensada (movimiento del edificio)", estilo: "accent" },
          { nombre: "Cruda (incluye el movimiento de la cámara)", estilo: "punteada" },
        ]}
        alto={212}
      >
        {espectro ? (
          <CurvasEspectro espectro={espectro} picos={picos} />
        ) : (
          <p style={{ margin: 0, color: "var(--text-2)" }}>Esta medición no trae espectro: no hubo señal suficiente para calcularlo.</p>
        )}
      </Grafica>
    </Superficie>
  );
}
