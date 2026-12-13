import { useEffect, useMemo, useRef, useState } from "react";

import { Boton } from "../../../lib/ui";
import { useTamano } from "../lienzo";
import { Conmutador } from "./Conmutador";
import { opacidades } from "./Comparacion";
import type { Contorno, EstadoFormas, Formas, Trayectoria } from "./datos";

const FACTORES = [1, 5, 20] as const;
type Factor = (typeof FACTORES)[number];
const LENTA = 0.25;

const METODO: Record<Contorno["metodo"], string> = {
  grabcut: "contorno por GrabCut",
  umbral: "contorno por umbral de textura",
  rectangulo: "no se pudo separar la forma: es el rectángulo marcado",
  modelo: "contorno hecho por el modelo",
};

function nombreDe(c: Contorno): string {
  if (c.tipo === "piso") return `Piso ${c.piso ?? ""}`.trim();
  return `Referencia ${c.zona_id.replace(/^referencia-/, "")}`;
}

/** Posición guardada del centroide en el instante `t`, interpolada entre los dos puntos vecinos. */
function posicion(tr: Trayectoria, t: number): [number, number] {
  const n = tr.t_s.length;
  if (t <= tr.t_s[0]) return [tr.x_px[0], tr.y_px[0]];
  if (t >= tr.t_s[n - 1]) return [tr.x_px[n - 1], tr.y_px[n - 1]];
  let i = 1;
  while (i < n - 1 && tr.t_s[i] < t) i += 1;
  const k = (t - tr.t_s[i - 1]) / Math.max(1e-9, tr.t_s[i] - tr.t_s[i - 1]);
  return [tr.x_px[i - 1] + k * (tr.x_px[i] - tr.x_px[i - 1]), tr.y_px[i - 1] + k * (tr.y_px[i] - tr.y_px[i - 1])];
}

const util = (tr: Trayectoria | undefined): tr is Trayectoria => tr !== undefined && !tr.perdida && tr.t_s.length > 0;

/** Lo que una capa necesita para dibujarse: sus trayectorias por zona y el movimiento de la cámara. */
function prepararCapa(formas: Formas) {
  const porZona = new Map(formas.trayectorias.map((t) => [t.zona_id, t]));
  const referencias = formas.contornos.filter((c) => c.tipo === "referencia").map((c) => porZona.get(c.zona_id)).filter(util);
  const duracion = Math.max(0, ...formas.trayectorias.filter(util).map((t) => t.t_s[t.t_s.length - 1]));
  /** Desplazamiento de la cámara en `t`: el promedio del de las referencias. */
  const camara = (t: number): [number, number] => {
    if (referencias.length === 0) return [0, 0];
    let sx = 0;
    let sy = 0;
    for (const r of referencias) {
      const [x, y] = posicion(r, t);
      sx += x - r.x_px[0];
      sy += y - r.y_px[0];
    }
    return [sx / referencias.length, sy / referencias.length];
  };
  return { formas, porZona, duracion, camara, hayReferencias: referencias.length > 0 };
}

type Capa = ReturnType<typeof prepararCapa> & { clave: "antes" | "ahora"; opacidad: number };

// Escenario: la foto de referencia con el contorno de cada zona encima y la trayectoria guardada de su centroide.
// El movimiento se dibuja ampliado por un factor que siempre está a la vista; ×1 es la escala real.
export function Escenario({
  antes,
  ahora,
  mezcla,
  mismaPrueba,
  rotuloAntes,
  rotuloAhora,
}: {
  antes: EstadoFormas;
  ahora: EstadoFormas;
  mezcla: number;
  /** Antes y ahora son la misma medición: se dibuja una sola capa. */
  mismaPrueba: boolean;
  rotuloAntes: string;
  rotuloAhora: string;
}) {
  const { caja, W } = useTamano<HTMLDivElement>({ W: 480, H: 360 });
  const [factor, setFactor] = useState<Factor>(5);
  const [lenta, setLenta] = useState(false);
  const [t, setT] = useState(0);
  const [reproduciendo, setReproduciendo] = useState(false);
  const [sobre, setSobre] = useState<string | null>(null);
  const [fijada, setFijada] = useState<string | null>(null);
  const [sinCamara, setSinCamara] = useState(false);
  const [fotoRota, setFotoRota] = useState<string | null>(null);

  const op = opacidades(mezcla);
  const formasAntes = mismaPrueba ? null : (antes.formas ?? null);
  const formasAhora = ahora.formas ?? null;
  const capas = useMemo(() => {
    const lista: Capa[] = [];
    if (formasAntes) lista.push({ ...prepararCapa(formasAntes), clave: "antes", opacidad: 1 });
    if (formasAhora) lista.push({ ...prepararCapa(formasAhora), clave: "ahora", opacidad: 1 });
    return lista;
  }, [formasAntes, formasAhora]);
  const duracion = Math.max(0, ...capas.map((c) => c.duracion));
  const hayReferencias = capas.some((c) => c.hayReferencias);

  // La reproducción solo arranca cuando el usuario la pide; nunca sola.
  const ritmo = useRef({ lenta, duracion, t });
  ritmo.current = { lenta, duracion, t };
  useEffect(() => {
    if (!reproduciendo) return;
    let cuadro = 0;
    let previo: number | null = null;
    const paso = (ahoraMs: number) => {
      const dt = previo === null ? 0 : (ahoraMs - previo) / 1000;
      previo = ahoraMs;
      const siguiente = ritmo.current.t + dt * (ritmo.current.lenta ? LENTA : 1);
      if (siguiente >= ritmo.current.duracion) {
        setT(ritmo.current.duracion);
        setReproduciendo(false);
        return;
      }
      ritmo.current.t = siguiente;
      setT(siguiente);
      cuadro = requestAnimationFrame(paso);
    };
    cuadro = requestAnimationFrame(paso);
    return () => cancelAnimationFrame(cuadro);
  }, [reproduciendo]);

  const cargando = ahora.formas === undefined || (!mismaPrueba && antes.formas === undefined);
  const error = ahora.error ?? antes.error;

  if (capas.length === 0) {
    return (
      <div className="pulso-escenario">
        <div ref={caja} className="pulso-lienzo pulso-vacio" style={{ aspectRatio: "4 / 3" }}>
          {cargando ? (
            <p>Buscando las formas guardadas de esta prueba…</p>
          ) : error ? (
            <p role="alert">{error}</p>
          ) : (
            <>
              <p>
                <strong>Esta prueba no tiene formas guardadas.</strong>
              </p>
              <p>
                El nodo de esta laptop todavía no guarda la foto ni los contornos al medir: solo existen cuando un nodo los envía al servidor. Aquí no se dibuja nada que no se
                haya medido.
              </p>
            </>
          )}
        </div>
      </div>
    );
  }

  // La foto y el sistema de coordenadas son los de la capa que el control deja al frente.
  const frente = (mezcla < 50 ? capas.find((c) => c.clave === "antes") : capas.find((c) => c.clave === "ahora")) ?? capas[capas.length - 1];
  const { ancho_px: ancho, alto_px: alto } = frente.formas.foto;
  const urlFoto = frente.formas.foto.disponible ? frente.formas.foto.url : null;
  const conFoto = urlFoto !== null && fotoRota !== urlFoto;
  const escala = Math.max(0.1, W / ancho);
  const letra = 16 / escala;
  const activa = sobre ?? fijada;
  const tiempo = Math.min(t, duracion);

  const dibujarCapa = (capa: Capa) => {
    const sx = ancho / capa.formas.foto.ancho_px;
    const sy = alto / capa.formas.foto.alto_px;
    const color = capa.clave === "antes" ? "var(--serie-2)" : "var(--accent)";
    const [cx, cy] = sinCamara ? capa.camara(tiempo) : [0, 0];
    return (
      <g key={capa.clave} data-capa={capa.clave} opacity={capas.length > 1 ? op[capa.clave] : 1} className="pulso-curva" transform={sx === 1 && sy === 1 ? undefined : `scale(${sx} ${sy})`}>
        {capa.formas.contornos.map((c) => {
          const tr = capa.porZona.get(c.zona_id);
          const esPiso = c.tipo === "piso";
          const elegida = activa === c.zona_id;
          let dx = 0;
          let dy = 0;
          let rastro: string | null = null;
          if (util(tr)) {
            const [px, py] = posicion(tr, tiempo);
            dx = (px - tr.x_px[0] - cx) * factor;
            dy = (py - tr.y_px[0] - cy) * factor;
            rastro = tr.t_s
              .map((ti, i) => {
                const [kx, ky] = sinCamara ? capa.camara(ti) : [0, 0];
                return `${(c.centroide.x_px + (tr.x_px[i] - tr.x_px[0] - kx) * factor).toFixed(2)},${(c.centroide.y_px + (tr.y_px[i] - tr.y_px[0] - ky) * factor).toFixed(2)}`;
              })
              .join(" ");
          }
          const puntos = c.puntos_px.map(([px, py]) => `${px},${py}`).join(" ");
          const nombre = nombreDe(c);
          return (
            <g
              key={c.zona_id}
              role="button"
              tabIndex={0}
              aria-pressed={fijada === c.zona_id}
              aria-label={`${nombre}: ver su posición y su movimiento`}
              className="pulso-zona"
              onPointerEnter={() => setSobre(c.zona_id)}
              onPointerLeave={() => setSobre(null)}
              onFocus={() => setSobre(c.zona_id)}
              onBlur={() => setSobre(null)}
              onClick={() => setFijada((f) => (f === c.zona_id ? null : c.zona_id))}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  setFijada((f) => (f === c.zona_id ? null : c.zona_id));
                }
              }}
            >
              {rastro && (
                <polyline points={rastro} fill="none" stroke="var(--surface)" strokeWidth={elegida ? 5 : 3} strokeLinejoin="round" vectorEffect="non-scaling-stroke" opacity={elegida ? 1 : 0.7} />
              )}
              {rastro && (
                <polyline points={rastro} fill="none" stroke={esPiso ? color : "var(--text)"} strokeWidth={elegida ? 2.5 : 1.25} strokeLinejoin="round" vectorEffect="non-scaling-stroke" opacity={elegida ? 1 : 0.7} />
              )}
              <g transform={`translate(${dx.toFixed(3)} ${dy.toFixed(3)})`}>
                <polygon points={puntos} fill="none" stroke="var(--surface)" strokeWidth={elegida ? 7 : 5} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
                <polygon
                  points={puntos}
                  fill={esPiso ? color : "var(--text)"}
                  fillOpacity={elegida ? 0.3 : esPiso ? 0.14 : 0.06}
                  stroke={esPiso ? color : "var(--text)"}
                  strokeWidth={elegida ? 4 : esPiso ? 2.5 : 2}
                  strokeDasharray={esPiso ? (capa.clave === "antes" ? "8 5" : undefined) : "3 4"}
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                />
                <circle cx={c.centroide.x_px} cy={c.centroide.y_px} r={(elegida ? 5 : 3) / escala} fill={esPiso ? color : "var(--text)"} stroke="var(--surface)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
              </g>
              {capa === frente && (esPiso || elegida) && (
                <text
                  x={c.caja.x + c.caja.ancho + 6 / escala}
                  y={c.caja.y + letra}
                  fontSize={letra}
                  fontWeight="600"
                  fill="var(--text)"
                  stroke="var(--surface)"
                  strokeWidth={3 / escala}
                  strokeLinejoin="round"
                  paintOrder="stroke"
                  textAnchor={c.caja.x + c.caja.ancho + 90 / escala > ancho ? "end" : "start"}
                  transform={c.caja.x + c.caja.ancho + 90 / escala > ancho ? `translate(${-(c.caja.ancho + 12 / escala)} 0)` : undefined}
                >
                  {nombre}
                </text>
              )}
            </g>
          );
        })}
      </g>
    );
  };

  const capaDeActiva = activa ? (capas.find((c) => c === frente && c.formas.contornos.some((z) => z.zona_id === activa)) ?? capas.find((c) => c.formas.contornos.some((z) => z.zona_id === activa))) : undefined;
  const zona = capaDeActiva?.formas.contornos.find((z) => z.zona_id === activa);
  const trZona = zona ? capaDeActiva?.porZona.get(zona.zona_id) : undefined;
  const faltante = !cargando && capas.length === 1 && !mismaPrueba ? (capas[0].clave === "ahora" ? rotuloAntes : rotuloAhora) : null;

  return (
    <div className="pulso-escenario">
      <div className="pulso-escenario-cabeza">
        <p className="pulso-factor">{factor === 1 ? "Movimiento a escala real (×1)" : `Movimiento ampliado ×${factor}`}</p>
        {!conFoto && <p className="pulso-nota">Sin foto de referencia: contornos sobre fondo neutro</p>}
      </div>
      <div ref={caja} className="pulso-lienzo" style={{ aspectRatio: `${ancho} / ${alto}` }}>
        <svg viewBox={`0 0 ${ancho} ${alto}`} role="group" aria-label="Contornos de cada zona sobre la foto de referencia" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          {conFoto && <image href={urlFoto} width={ancho} height={alto} preserveAspectRatio="none" onError={() => setFotoRota(urlFoto)} />}
          {capas.map(dibujarCapa)}
        </svg>
      </div>
      <p className="pulso-zona-dato" role="status">
          {zona
            ? `${nombreDe(zona)} · centroide (${zona.centroide.x_px.toFixed(2)}, ${zona.centroide.y_px.toFixed(2)}) px · área ${zona.area_px2.toFixed(1)} px² · ${
                zona.metodo === "modelo" ? `contorno hecho por ${capaDeActiva?.formas.modelo}` : METODO[zona.metodo]
              } · ${
                trZona === undefined
                  ? "sin trayectoria guardada"
                  : trZona.perdida
                    ? "perdió sus puntos durante la medición"
                    : `trayectoria de ${trZona.t_s.length} puntos`
              }`
            : "Toca una zona para ver su posición exacta y su movimiento."}
      </p>

      <div className="pulso-controles">
        <Boton
          tam="sm"
          variante="secundario"
          disabled={duracion <= 0}
          onClick={() => {
            if (!reproduciendo && tiempo >= duracion) setT(0);
            setReproduciendo((r) => !r);
          }}
        >
          <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
            {reproduciendo ? <path d="M2 1h3v10H2zM7 1h3v10H7z" fill="currentColor" /> : <path d="M2 1l9 5-9 5z" fill="currentColor" />}
          </svg>
          {reproduciendo ? "Pausar" : "Reproducir"}
        </Boton>
        <input
          type="range"
          className="pulso-tiempo"
          min={0}
          max={Math.max(0.1, duracion)}
          step={0.05}
          value={tiempo}
          disabled={duracion <= 0}
          aria-label="Instante de la medición"
          aria-valuetext={`${tiempo.toFixed(2)} segundos de ${duracion.toFixed(2)}`}
          onChange={(e) => {
            setReproduciendo(false);
            setT(Number(e.target.value));
          }}
        />
        <span className="num pulso-reloj">
          {tiempo.toFixed(2)} s de {duracion.toFixed(2)} s
        </span>
      </div>
      <div className="pulso-controles">
        <Conmutador
          etiqueta="Velocidad de la reproducción"
          valor={lenta ? "lenta" : "real"}
          alCambiar={(v) => setLenta(v === "lenta")}
          opciones={[
            { valor: "real", texto: "Velocidad real" },
            { valor: "lenta", texto: "Cámara lenta" },
          ]}
        />
        <Conmutador etiqueta="Ampliación del movimiento" valor={factor} alCambiar={setFactor} opciones={FACTORES.map((f) => ({ valor: f, texto: `×${f}` }))} />
        {hayReferencias && (
          <label className="pulso-casilla">
            <input type="checkbox" checked={sinCamara} onChange={(e) => setSinCamara(e.target.checked)} />
            Restar el movimiento de la cámara
          </label>
        )}
      </div>
      <p className="pulso-nota">
        {duracion <= 0 ? "Estas formas no traen trayectoria: se dibuja solo la posición inicial. " : ""}
        {faltante ? `${faltante}: sin formas guardadas; se dibuja solo la otra prueba. ` : ""}
        Contornos de {frente.formas.modelo}
        {frente.formas.demo_data ? " sobre video sintético" : ""}; sirven para dibujar, la frecuencia no sale de ellos. Trayectoria guardada a 10 puntos por segundo como máximo.
      </p>
    </div>
  );
}
