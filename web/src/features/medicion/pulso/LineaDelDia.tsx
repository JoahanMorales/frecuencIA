import { useEffect, type ReactNode } from "react";

import type { EventoSismico } from "../../../lib/datos";
import { Boton, ChipEstado, FormaEstadoG, InsigniaDato, Superficie } from "../../../lib/ui";
import { useTamano } from "../lienzo";
import type { EntradaSerie, Historial, Ventana } from "./datos";
import { Conmutador } from "./Conmutador";
import { diaYHora, hora, hz, pct, plural } from "./formato";

const ALTO = 300;
const M = { l: 96, r: 16, t: 48, b: 96 };
const ANCHO_PRUEBA = 58;
const ANCHO_SISMO = 56;

type Columna = { tipo: "prueba"; entrada: EntradaSerie; n: number; x: number; ancho: number } | { tipo: "sismo"; evento: EventoSismico; x: number; ancho: number };

/** Marcas del eje de frecuencia: pasos redondos que cubren lo medido. */
function marcas(lo: number, hi: number): number[] {
  const paso = [0.05, 0.1, 0.2, 0.5, 1, 2, 5].find((p) => (hi - lo) / p <= 4) ?? 5;
  const lista: number[] = [];
  for (let v = Math.ceil(lo / paso) * paso; v <= hi + 1e-9; v += paso) lista.push(Number(v.toFixed(2)));
  return lista;
}

function Lectura({ rotulo, valor, u, vacio, origen }: { rotulo: string; valor: number | null; u: number | null; vacio: string; origen: string }) {
  return (
    <div className="pulso-lectura" title={origen}>
      <p className="pulso-rotulo">{rotulo}</p>
      {valor === null ? (
        <p className="pulso-lectura-vacia">{vacio}</p>
      ) : (
        <p className="pulso-lectura-valor num">
          <span className="pulso-cifra pulso-cifra-media">{pct(valor)}</span>
          <span className="pulso-resto">{u === null ? "%" : `% ± ${pct(u)}`}</span>
        </p>
      )}
    </div>
  );
}

// Línea del día: todas las pruebas del edificio en orden, con su frecuencia y su incertidumbre. Las aceptadas
// llevan la forma de su estado; las rechazadas, una cruz en su propio renglón; los sismos, una línea vertical.
export function LineaDelDia({
  historial,
  elegida,
  alElegir,
  ventana,
  alCambiarVentana,
  alVerComparacion,
}: {
  historial: Historial;
  elegida: string | null;
  alElegir: (medicionId: string) => void;
  ventana: Ventana;
  alCambiarVentana: (ventana: Ventana) => void;
  /** Lleva la vista a la comparación de arriba, que es donde se carga la prueba elegida. */
  alVerComparacion?: () => void;
}) {
  const { caja, W } = useTamano<HTMLDivElement>({ W: 900, H: ALTO });
  const { serie, eventos, resumen } = historial;
  const primeraId = resumen?.primera?.medicion_id ?? null;
  const actual = serie.find((e) => e.medicion_id === elegida) ?? null;
  const nombreSismo = new Map(eventos.map((e) => [e.id, e.nombre]));

  // Pruebas y sismos en una sola fila, por hora.
  const orden = [
    ...serie.map((entrada, i) => ({ t: entrada.tomada_en, tipo: "prueba" as const, entrada, n: i + 1 })),
    ...eventos.map((evento) => ({ t: evento.iniciado_en, tipo: "sismo" as const, evento })),
  ].sort((a, b) => new Date(a.t).getTime() - new Date(b.t).getTime() || (a.tipo === "sismo" ? -1 : 1));
  const minimo = orden.reduce((s, o) => s + (o.tipo === "prueba" ? ANCHO_PRUEBA : ANCHO_SISMO), 0);
  const total = Math.max(W, M.l + M.r + minimo);
  // Con pocas pruebas las columnas no se estiran hasta llenar: quedan juntas, a la izquierda.
  const estira = Math.min(1.8, (total - M.l - M.r) / Math.max(1, minimo));
  let cursor = M.l;
  const columnas: Columna[] = orden.map((o) => {
    const ancho = (o.tipo === "prueba" ? ANCHO_PRUEBA : ANCHO_SISMO) * estira;
    const x = cursor + ancho / 2;
    cursor += ancho;
    return o.tipo === "prueba" ? { tipo: "prueba", entrada: o.entrada, n: o.n, x, ancho } : { tipo: "sismo", evento: o.evento, x, ancho };
  });
  const pruebas = columnas.filter((c): c is Extract<Columna, { tipo: "prueba" }> => c.tipo === "prueba");
  const aceptadas = pruebas.filter((c) => c.entrada.aceptada && c.entrada.f0_hz !== null);

  const valores = aceptadas.flatMap((c) => [(c.entrada.f0_hz as number) - (c.entrada.incertidumbre_hz ?? 0), (c.entrada.f0_hz as number) + (c.entrada.incertidumbre_hz ?? 0)]);
  const vMin = valores.length ? Math.min(...valores) : 0;
  const vMax = valores.length ? Math.max(...valores) : 1;
  const holgura = Math.max(0.1, (vMax - vMin) * 0.2);
  const lo = vMin - holgura;
  const hi = vMax + holgura;
  const base = ALTO - M.b;
  const y = (v: number) => base - ((v - lo) / Math.max(1e-9, hi - lo)) * (base - M.t);
  const yRechazadas = ALTO - 66;
  const puntoPrimera = aceptadas.find((c) => c.entrada.medicion_id === primeraId);
  const puntoElegida = aceptadas.find((c) => c.entrada.medicion_id === elegida);

  const columnaElegida = pruebas.find((c) => c.entrada.medicion_id === elegida);

  // La prueba elegida queda a la vista aunque la línea no quepa a lo ancho.
  const xElegida = columnaElegida?.x ?? null;
  useEffect(() => {
    const el = caja.current;
    if (!el || xElegida === null || el.scrollWidth <= el.clientWidth) return;
    el.scrollLeft = Math.max(0, xElegida - el.clientWidth / 2);
  }, [caja, xElegida, total]);

  let detalle: ReactNode = null;
  if (actual) {
    const n = serie.indexOf(actual) + 1;
    detalle = (
      <p className="pulso-detalle">
        <strong>
          Prueba {n} de {serie.length} · {diaYHora(actual.tomada_en)}
        </strong>
        {actual.aceptada && actual.f0_hz !== null ? (
          <span className="num">
            {hz(actual.f0_hz)}
            {actual.incertidumbre_hz === null ? "" : ` ± ${hz(actual.incertidumbre_hz)}`} Hz
          </span>
        ) : (
          <span>Rechazada: {actual.motivo_rechazo ?? "sin motivo registrado"}</span>
        )}
        {(actual.aceptada || actual.estado.color === "gris") && <ChipEstado color={actual.estado.color} texto={actual.estado.texto} />}
        {actual.evento_id && <span>Durante el sismo «{nombreSismo.get(actual.evento_id) ?? "registrado"}»</span>}
        {actual.demo_data && <InsigniaDato texto={actual.origen === "sintetico" ? "Dato sintético" : "Dato del simulacro"} tam="md" />}
        {alVerComparacion && (
          <Boton tam="sm" variante="secundario" onClick={alVerComparacion}>
            Ver su comparación
          </Boton>
        )}
      </p>
    );
  }

  return (
    <Superficie tam="sm" className="pulso-linea" aria-label="Línea del día">
      <div className="pulso-linea-cabeza">
        <h2 className="pulso-titulo">{ventana === "hoy" ? "Línea del día" : "Todas las pruebas del edificio"}</h2>
        {historial.demo_data && <InsigniaDato texto="Incluye datos sintéticos" tam="md" />}
        <span className="pulso-empuje" />
        <Conmutador
          etiqueta="Qué pruebas se muestran"
          valor={ventana}
          alCambiar={alCambiarVentana}
          opciones={[
            { valor: "hoy", texto: "Hoy" },
            { valor: "todo", texto: "Todo el historial" },
          ]}
        />
      </div>

      {serie.length === 0 || !resumen ? (
        <div className="pulso-vacio pulso-vacio-bajo">
          <p>
            <strong>{ventana === "hoy" ? "Hoy no se ha hecho ninguna prueba de este edificio." : "Este edificio todavía no tiene pruebas."}</strong>
          </p>
          <p>Toma el pulso para empezar la línea: cada prueba, aceptada o rechazada, aparece aquí.</p>
        </div>
      ) : (
        <>
          <div className="pulso-lecturas pulso-lecturas-linea">
            <Lectura
              rotulo="Caída de la primera a la última"
              valor={resumen.caida_total_pct}
              u={resumen.u_caida_total_pct}
              vacio="no medida"
              origen="resumen.caida_total_pct del historial: última aceptada contra la primera, con su incertidumbre propagada"
            />
            <Lectura
              rotulo="Elegida contra la primera"
              valor={actual?.caida_desde_inicio_pct ?? null}
              u={actual?.u_desde_inicio_pct ?? null}
              vacio="no medida"
              origen="caida_desde_inicio_pct de la prueba elegida"
            />
            <Lectura
              rotulo="Elegida contra la anterior"
              valor={actual?.caida_desde_anterior_pct ?? null}
              u={actual?.u_desde_anterior_pct ?? null}
              vacio="no medida"
              origen="caida_desde_anterior_pct de la prueba elegida"
            />
          </div>
          <p className="pulso-resumen">
            {resumen.primera && resumen.ultima && resumen.caida_total_hz !== null && (
              <span className="num">
                De {hz(resumen.primera.f0_hz)} Hz ({hora(resumen.primera.tomada_en)}) a {hz(resumen.ultima.f0_hz)} Hz ({hora(resumen.ultima.tomada_en)}):{" "}
                {resumen.caida_total_hz.toFixed(3).replace("-", "−")}
                {resumen.incertidumbre_caida_total_hz === null ? "" : ` ± ${resumen.incertidumbre_caida_total_hz.toFixed(3)}`} Hz.{" "}
              </span>
            )}
            {resumen.caida_total_pct === null && "Con una sola prueba aceptada no hay caída que medir. "}
            {plural(resumen.aceptadas, "aceptada", "aceptadas")} · {plural(resumen.rechazadas, "rechazada", "rechazadas")} ·{" "}
            {plural(resumen.eventos_en_medio, "sismo en medio", "sismos en medio")}
          </p>
          {resumen.nota && <p className="pulso-aviso">{resumen.nota}</p>}

          <div role="group" aria-label="Pruebas del edificio" className="pulso-linea-marco">
          <div className="pulso-linea-eje" style={{ width: M.l, height: ALTO }} aria-hidden="true">
            {marcas(lo, hi).map((v) => (
              <span key={v} className="num" style={{ top: y(v) }}>
                {v.toFixed(2)} Hz
              </span>
            ))}
            <span style={{ top: yRechazadas }}>Rechazadas</span>
          </div>
          <div ref={caja} className="pulso-linea-caja" tabIndex={total > W ? 0 : undefined} aria-label={total > W ? "Línea de pruebas: se desplaza a lo ancho" : undefined}>
            <div style={{ position: "relative", width: total, height: ALTO }}>
              <svg viewBox={`0 0 ${total} ${ALTO}`} width={total} height={ALTO} aria-hidden="true" style={{ display: "block", fontFamily: "var(--body)" }}>
                {columnaElegida && <rect x={columnaElegida.x - columnaElegida.ancho / 2} y={0} width={columnaElegida.ancho} height={ALTO} fill="var(--tint)" />}
                {marcas(lo, hi).map((v) => (
                  <g key={v}>
                    <line x1={M.l} y1={y(v)} x2={total - M.r} y2={y(v)} stroke="var(--line)" strokeWidth="1" />
                  </g>
                ))}
                <line x1={M.l} y1={yRechazadas} x2={total - M.r} y2={yRechazadas} stroke="var(--line)" strokeWidth="1" strokeDasharray="2 4" />

                {columnas.map((c) =>
                  c.tipo === "sismo" ? (
                    <g key={c.evento.id}>
                      <line x1={c.x} y1={8} x2={c.x} y2={ALTO - 44} stroke="var(--text)" strokeWidth="2" strokeDasharray="6 4" />
                      <text x={c.x} y={ALTO - 26} textAnchor="middle" fontSize="16" fontWeight="600" fill="var(--text)">
                        Sismo
                      </text>
                      <text x={c.x} y={ALTO - 6} textAnchor="middle" fontSize="16" fill="var(--text-2)" className="num">
                        {hora(c.evento.iniciado_en)}
                      </text>
                    </g>
                  ) : null,
                )}

                {aceptadas.length > 1 && (
                  <polyline fill="none" stroke="var(--text-2)" strokeWidth="1.5" points={aceptadas.map((c) => `${c.x.toFixed(1)},${y(c.entrada.f0_hz as number).toFixed(1)}`).join(" ")} />
                )}
                {puntoPrimera && puntoElegida && puntoPrimera !== puntoElegida && (
                  <line
                    x1={puntoPrimera.x}
                    y1={y(puntoPrimera.entrada.f0_hz as number)}
                    x2={puntoElegida.x}
                    y2={y(puntoElegida.entrada.f0_hz as number)}
                    stroke="var(--accent)"
                    strokeWidth="2.5"
                    strokeDasharray="2 5"
                    strokeLinecap="round"
                    data-marca="primera-contra-elegida"
                  />
                )}

                {pruebas.map((c) => {
                  const e = c.entrada;
                  const esElegida = e.medicion_id === elegida;
                  const esPrimera = e.medicion_id === primeraId;
                  const conPunto = e.aceptada && e.f0_hz !== null;
                  const cy = conPunto ? y(e.f0_hz as number) : yRechazadas;
                  const inc = e.incertidumbre_hz ?? 0;
                  return (
                    <g key={e.medicion_id}>
                      {conPunto ? (
                        <g data-marca="aceptada">
                          {inc > 0 && (
                            <path
                              d={`M${c.x} ${y((e.f0_hz as number) + inc)} V${y((e.f0_hz as number) - inc)} M${c.x - 6} ${y((e.f0_hz as number) + inc)} h12 M${c.x - 6} ${y((e.f0_hz as number) - inc)} h12`}
                              stroke="var(--text)"
                              strokeWidth="2"
                              fill="none"
                            />
                          )}
                          {(esElegida || esPrimera) && <circle cx={c.x} cy={cy} r={esElegida ? 17 : 14} fill="var(--surface)" stroke="var(--text)" strokeWidth={esElegida ? 3 : 1.5} strokeDasharray={esElegida ? undefined : "3 3"} />}
                          <g transform={`translate(${c.x - 10.5} ${cy - 10.5}) scale(1.5)`}>
                            <FormaEstadoG color={e.estado.color} />
                          </g>
                          <text x={c.x} y={Math.max(18, y((e.f0_hz as number) + inc) - 22)} textAnchor="middle" fontSize={esElegida ? 18 : 16} fontWeight="600" fill="var(--text)" className="num" stroke="var(--surface)" strokeWidth="4" paintOrder="stroke">
                            {hz(e.f0_hz as number)}
                          </text>
                        </g>
                      ) : (
                        <g data-marca="rechazada">
                          {esElegida && <circle cx={c.x} cy={cy} r={17} fill="var(--surface)" stroke="var(--text)" strokeWidth="3" />}
                          <path d={`M${c.x - 7} ${cy - 7} l14 14 M${c.x + 7} ${cy - 7} l-14 14`} stroke="var(--text)" strokeWidth="3" strokeLinecap="round" />
                        </g>
                      )}
                      <text x={c.x} y={ALTO - 26} textAnchor="middle" fontSize="16" fontWeight={esElegida ? 600 : 400} fill="var(--text)" className="num">
                        {hora(e.tomada_en)}
                      </text>
                      <text x={c.x} y={ALTO - 6} textAnchor="middle" fontSize="16" fontWeight={esPrimera || esElegida ? 600 : 400} fill={esPrimera || esElegida ? "var(--text)" : "var(--text-2)"}>
                        {esPrimera ? "primera" : esElegida ? "elegida" : `n.º ${c.n}`}
                      </text>
                    </g>
                  );
                })}
              </svg>
              {pruebas.map((c) => {
                const e = c.entrada;
                const medida = e.aceptada && e.f0_hz !== null ? `aceptada, ${hz(e.f0_hz)}${e.incertidumbre_hz === null ? "" : ` ± ${hz(e.incertidumbre_hz)}`} Hz` : `rechazada: ${e.motivo_rechazo ?? "sin motivo registrado"}`;
                return (
                  <button
                    key={e.medicion_id}
                    type="button"
                    className="pulso-punto"
                    aria-pressed={e.medicion_id === elegida}
                    aria-label={`Prueba ${c.n} de ${serie.length}, ${hora(e.tomada_en)}, ${medida}`}
                    title={`${diaYHora(e.tomada_en)} · ${medida}`}
                    style={{ left: c.x - c.ancho / 2, width: c.ancho }}
                    onClick={() => alElegir(e.medicion_id)}
                  />
                );
              })}
            </div>
          </div>
            {eventos.length > 0 && (
              <ul className="pulso-sismos" aria-label="Sismos en la línea">
                {eventos.map((ev) => (
                  <li key={ev.id}>
                    Sismo «{ev.nombre}»: abierto a las {hora(ev.iniciado_en)}
                    {ev.cerrado_en ? `, cerrado a las ${hora(ev.cerrado_en)}` : ", sigue abierto"}
                  </li>
                ))}
              </ul>
            )}
          </div>

          {detalle}
          <ul className="pulso-claves" aria-label="Cómo leer la línea">
            <li>
              <svg width="20" height="20" viewBox="0 0 14 14" aria-hidden="true">
                <FormaEstadoG color="verde" />
              </svg>
              Aceptada: la forma es su estado; la barra, su incertidumbre
            </li>
            <li>
              <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
                <path d="M4 4l12 12M16 4L4 16" stroke="var(--text)" strokeWidth="3" strokeLinecap="round" />
              </svg>
              Rechazada: no cuenta para ninguna caída
            </li>
            <li>
              <svg width="26" height="20" viewBox="0 0 26 20" aria-hidden="true">
                <line x1="1" y1="10" x2="25" y2="10" stroke="var(--accent)" strokeWidth="2.5" strokeDasharray="2 5" strokeLinecap="round" />
              </svg>
              Primera contra elegida
            </li>
          </ul>
          <p className="pulso-nota">Toca una prueba para compararla arriba contra la primera. Es tamizaje: una caída de frecuencia no certifica daño.</p>
        </>
      )}
    </Superficie>
  );
}
