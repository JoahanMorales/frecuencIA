import { AnimatePresence, motion, MotionConfig } from "motion/react";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  abrirEvento,
  apagarSimulacro,
  cerrarEvento,
  encenderSimulacro,
  useEdificios,
  useEventoAbierto,
  usePrioridad,
  type Edificio,
} from "../../lib/datos";
import {
  Boton,
  ChipEstado,
  EncabezadoSeccion,
  Leyenda,
  PageHeader,
  PageLayout,
  Superficie,
  ir,
  type ColorEstado,
} from "../../lib/ui";
import { cargarMapLibre, soportaWebGL, type MapLibre } from "./ciudad3d";
import { ATRIBUCION_LOCAL, URL_ATRIBUCION_LOCAL, probarTeselasOsm, useContorno } from "./geo";
import { Mapa3D } from "./Mapa3D";
import { MapaContorno } from "./MapaContorno";
import { MapaLeaflet } from "./MapaLeaflet";
import { aMarcador } from "./marcador";

// Centro de mando · receta mapa + panel · héroe: el mapa de la CDMX con los edificios por estado.
type Teselas = "probando" | "osm" | "local";

function hora(iso: string): string {
  return new Date(iso).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", timeZone: "America/Mexico_City" });
}

export default function PantallaMapa({
  probarTeselas = probarTeselasOsm,
  cargarMapa3d = soportaWebGL() ? cargarMapLibre : null,
}: {
  probarTeselas?: () => Promise<boolean>;
  /** Carga MapLibre GL para la vista 3D; null (sin WebGL) deja el mapa plano. */
  cargarMapa3d?: (() => Promise<MapLibre>) | null;
}) {
  const edificios = useEdificios();
  const evento = useEventoAbierto();
  const eventoId = evento.estado === "datos" ? evento.datos.id : null;
  const prioridad = usePrioridad(eventoId);
  const { geo, falla: fallaContorno } = useContorno();
  const [teselas, setTeselas] = useState<Teselas>("probando");
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);

  useEffect(() => {
    let vivo = true;
    probarTeselas().then((ok) => vivo && setTeselas(ok ? "osm" : "local"));
    return () => {
      vivo = false;
    };
  }, [probarTeselas]);
  const alFallarTeselas = useCallback(() => setTeselas("local"), []);
  const [fallo3d, setFallo3d] = useState(false);
  const alFallar3d = useCallback(() => setFallo3d(true), []);
  const alAbrir = useCallback((id: string) => ir(`/edificio/${id}`), []);

  const lista: Edificio[] = edificios.estado === "datos" ? edificios.datos : [];
  const simulacroEncendido = lista.some((e) => e.demo_data);
  const marcadores = useMemo(() => lista.map(aMarcador), [lista]);
  const conteos = useMemo(() => {
    const c: Record<ColorEstado, number> = { rojo: 0, amarillo: 0, verde: 0, gris: 0 };
    for (const e of lista) c[e.estado.color] += 1;
    return c;
  }, [lista]);
  const simulados = useMemo(() => new Set(lista.filter((e) => e.demo_data).map((e) => e.id)), [lista]);

  async function accion(fn: () => Promise<unknown>, despues?: () => void) {
    setOcupado(true);
    setAviso(null);
    try {
      await fn();
      despues?.();
    } catch (e) {
      setAviso(e instanceof Error ? e.message : "No se pudo completar la acción.");
    } finally {
      setOcupado(false);
    }
  }

  const subtitulo =
    evento.estado === "datos"
      ? `${evento.datos.nombre} · registrado a las ${hora(evento.datos.iniciado_en)} · la lista se reordena con cada medición`
      : "Sin sismo registrado · los edificios muestran su último estado medido";

  // En pantalla ancha la leyenda y la atribución flotan sobre el mapa; en angosta van debajo para no tapar marcadores.
  const flotante = { background: "var(--surface)", border: "1px solid var(--line)", zIndex: 500 } as const;
  const heroe = (
    <div
      className="relative flex h-full w-full flex-col overflow-hidden"
      style={{ background: "var(--tint)", borderRadius: "var(--radius-md)", border: "1px solid var(--line)" }}
    >
      <div className="relative h-80 lg:h-auto lg:flex-1">
        {teselas === "osm" && cargarMapa3d && !fallo3d ? (
          <Mapa3D cargar={cargarMapa3d} geo={geo} marcadores={marcadores} alAbrir={alAbrir} alFallar={alFallar3d} />
        ) : teselas === "osm" ? (
          <MapaLeaflet geo={geo} marcadores={marcadores} alAbrir={alAbrir} alFallarTeselas={alFallarTeselas} />
        ) : (
          <MapaContorno geo={geo} marcadores={marcadores} alAbrir={alAbrir} />
        )}
      </div>
      <div
        className={`m-2 rounded-md px-3 py-2 lg:absolute lg:top-3 lg:m-0 lg:w-fit ${teselas === "osm" ? "lg:left-14" : "lg:left-3"}`}
        style={flotante}
      >
        <Leyenda conteos={conteos} textos={eventoId ? { gris: "Gris: sin línea base o sin medir" } : undefined} tam="sm" />
      </div>
      {teselas !== "osm" && (
        <p
          className="mx-2 mb-2 mt-0 rounded px-2 py-0.5 lg:absolute lg:bottom-2 lg:right-3 lg:m-0 lg:max-w-[calc(100%-24px)]"
          style={{ ...flotante, fontSize: 16, color: "var(--text-2)" }}
        >
          <a href={URL_ATRIBUCION_LOCAL} style={{ color: "var(--text-2)" }}>
            {ATRIBUCION_LOCAL}
          </a>
        </p>
      )}
      {fallaContorno && (
        <p className="absolute left-3 bottom-12 m-0" style={{ zIndex: 500, fontSize: 16, background: "var(--surface)", padding: "4px 8px", borderRadius: 4 }}>
          No se pudo cargar el contorno local de la ciudad.
        </p>
      )}
      {edificios.estado === "cargando" && <Centro texto="Cargando edificios…" />}
      {edificios.estado === "error" && (
        <Centro texto={`No se pudieron cargar los edificios: ${edificios.error}`} accion={<Boton tam="sm" onClick={edificios.recargar}>Reintentar</Boton>} />
      )}
      {edificios.estado === "vacio" && <Centro texto="Todavía no hay edificios monitoreados." />}
    </div>
  );

  return (
    <MotionConfig reducedMotion="user">
      <PageHeader
        titulo="Centro de mando"
        subtitulo={subtitulo}
        acciones={
          <>
            <button
              type="button"
              role="switch"
              aria-checked={simulacroEncendido}
              aria-label="Simulacro de ciudad"
              disabled={ocupado}
              onClick={() => accion(simulacroEncendido ? apagarSimulacro : encenderSimulacro, edificios.recargar)}
              className="flex items-center gap-2"
              style={{ background: "none", border: 0, cursor: "pointer", fontFamily: "var(--body)", fontSize: 16, color: "var(--text)", padding: 0 }}
            >
              <span
                aria-hidden="true"
                style={{ width: 40, height: 22, borderRadius: 999, background: simulacroEncendido ? "var(--accent)" : "var(--disabled)", position: "relative", transition: "background-color 150ms" }}
              >
                <span style={{ position: "absolute", top: 3, left: simulacroEncendido ? 21 : 3, width: 16, height: 16, borderRadius: 999, background: "var(--surface)", transition: "left 150ms" }} />
              </span>
              Simulacro de ciudad
            </button>
            {eventoId ? (
              <>
                <Boton variante="secundario" disabled={ocupado} onClick={() => accion(() => cerrarEvento(eventoId))}>
                  Cerrar sismo
                </Boton>
                <Boton variante="primario" onClick={() => ir("/medicion")}>
                  Tomar pulso
                </Boton>
              </>
            ) : (
              <Boton variante="primario" disabled={ocupado} onClick={() => accion(() => abrirEvento(`Sismo ${hora(new Date().toISOString())}`))}>
                Registrar sismo
              </Boton>
            )}
          </>
        }
      />
      {aviso && (
        <p role="alert" className="m-0" style={{ padding: "0 24px 8px", fontSize: 16, color: "var(--text)" }}>
          {aviso}
        </p>
      )}
      <PageLayout
        receta="mapa-panel"
        heroe={heroe}
        panel={
          eventoId ? (
            <PanelEvento prioridad={prioridad} simulados={simulados} />
          ) : (
            <PanelSinEvento conteos={conteos} />
          )
        }
      />
    </MotionConfig>
  );
}

function Centro({ texto, accion }: { texto: string; accion?: React.ReactNode }) {
  return (
    <div className="absolute inset-0 grid place-items-center" style={{ zIndex: 600, pointerEvents: "none" }}>
      <div className="flex flex-col items-center gap-2" style={{ background: "var(--surface)", padding: "12px 16px", borderRadius: "var(--radius-sm)", border: "1px solid var(--line)", fontSize: 17, pointerEvents: "auto" }}>
        {texto}
        {accion}
      </div>
    </div>
  );
}

function PanelSinEvento({ conteos }: { conteos: Record<ColorEstado, number> }) {
  return (
    <Superficie tam="sm" aria-label="Resumen por estado">
      <EncabezadoSeccion titulo="Resumen" tam="sm" />
      <p className="m-0" style={{ fontSize: 17, marginBottom: 12 }}>
        No hay un sismo registrado. Al registrarlo, todos los edificios pasan a gris «Pendiente de medir tras el sismo» hasta que se les vuelve a tomar el pulso.
      </p>
      <Leyenda conteos={conteos} tam="sm" />
    </Superficie>
  );
}

function PanelEvento({ prioridad, simulados }: { prioridad: ReturnType<typeof usePrioridad>; simulados: Set<string> }) {
  const orden = prioridad.estado === "datos" ? prioridad.datos.orden : [];
  const sinMedir = prioridad.estado === "datos" ? prioridad.datos.sin_medir : [];
  return (
    <>
      <Superficie tam="sm" aria-label="Revisar en este orden">
        <EncabezadoSeccion titulo="Revisar en este orden" tam="sm" />
        {prioridad.estado === "cargando" && <p className="m-0" style={{ fontSize: 16 }}>Calculando el orden…</p>}
        {prioridad.estado === "error" && <p className="m-0" style={{ fontSize: 16 }}>No se pudo calcular el orden: {prioridad.error}</p>}
        {(prioridad.estado === "vacio" || (prioridad.estado === "datos" && orden.length === 0)) && (
          <p className="m-0" style={{ fontSize: 16, color: "var(--text-2)" }}>
            Ningún edificio medido después del sismo muestra una caída mayor que su incertidumbre.
          </p>
        )}
        <ol aria-label="Orden de inspección" className="m-0 flex list-none flex-col gap-1 p-0">
          <AnimatePresence initial={false}>
            {orden.map((r) => {
              const sim = r.demo_data || simulados.has(r.edificio_id);
              return (
                <motion.li key={r.edificio_id} layout transition={{ duration: 0.35 }}>
                  <a
                    href={`#/edificio/${r.edificio_id}`}
                    className="grid items-center gap-3 no-underline"
                    style={{ gridTemplateColumns: "28px 1fr auto", padding: "8px 6px", borderRadius: 6, color: "var(--text)" }}
                  >
                    <span className="num" style={{ fontFamily: "var(--display)", fontSize: 30, lineHeight: 1, color: "var(--accent)" }}>
                      {r.prioridad}
                    </span>
                    <span className="min-w-0">
                      <span className="block" style={{ fontWeight: 600, fontSize: 17, overflowWrap: "anywhere" }}>
                        {r.nombre}
                        {sim && <span style={{ fontWeight: 400, color: "var(--text-2)" }}> · simulado</span>}
                      </span>
                      <ChipEstado color={r.color} texto={r.texto} tam="sm" />
                    </span>
                    <span className="num text-right" style={{ fontSize: 22, fontWeight: 600 }}>
                      −{r.caida_pct.toFixed(1)}
                      <span style={{ fontSize: 14, fontWeight: 400, color: "var(--text-2)" }}> %</span>
                    </span>
                  </a>
                </motion.li>
              );
            })}
          </AnimatePresence>
        </ol>
        <p className="m-0" style={{ fontSize: 14, color: "var(--text-2)", marginTop: 6 }}>
          Caída de la frecuencia natural respecto a la línea base. Umbrales de demostración, sin calibrar.
        </p>
      </Superficie>
      <Superficie tam="sm" aria-label="Sin medir después del sismo">
        <EncabezadoSeccion titulo="Sin medir después del sismo" tam="sm" />
        {sinMedir.length === 0 ? (
          <p className="m-0" style={{ fontSize: 16, color: "var(--text-2)" }}>
            Todos los edificios tienen una medición aceptada después del sismo.
          </p>
        ) : (
          <ul aria-label="Sin medir después del sismo" className="m-0 flex list-none flex-col gap-1 p-0" style={{ fontSize: 16 }}>
            {sinMedir.map((e) => (
              <li key={e.edificio_id} className="flex items-center justify-between gap-2">
                <a href={`#/edificio/${e.edificio_id}`} style={{ color: "var(--text)" }}>
                  {e.nombre}
                  {(e.demo_data || simulados.has(e.edificio_id)) && <span style={{ color: "var(--text-2)" }}> · simulado</span>}
                </a>
                <ChipEstado color="gris" texto="Sin medir" tam="sm" />
              </li>
            ))}
          </ul>
        )}
      </Superficie>
    </>
  );
}
