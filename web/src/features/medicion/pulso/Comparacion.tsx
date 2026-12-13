import { useState, type ReactNode } from "react";

import type { Espectro } from "../../../lib/datos";
import { ChipEstado } from "../../../lib/ui";
import { useTamano } from "../lienzo";
import { Conmutador } from "./Conmutador";
import type { EstadoDeEntrada } from "./datos";
import { hz, pct } from "./formato";

/** Un lado de la comparación. `f0_hz` null: la prueba no entregó frecuencia (rechazada o anulada). */
export interface Lado {
  medicionId: string;
  /** «Línea base», «Primera prueba», «Prueba elegida»… */
  rotulo: string;
  cuando: string;
  f0_hz: number | null;
  incertidumbre_hz: number | null;
  /** Por qué no hay frecuencia, si no la hay. */
  sinFrecuencia: string | null;
  /** null: no se dibuja curva de la torre para este lado. */
  espectro: Espectro | null;
  sintetico: boolean;
}

export interface Caida {
  /** «Caída contra la línea base» o «Caída desde la primera prueba». */
  rotulo: string;
  pct: number | null;
  u_pct: number | null;
  /** Por qué no hay caída, si no la hay. */
  sinCaida: string | null;
}

/** Cuánto se ve cada curva según el control: en el centro las dos completas, en un extremo solo una. */
export function opacidades(mezcla: number): { antes: number; ahora: number } {
  const v = Math.min(100, Math.max(0, mezcla)) / 100;
  const tenue = (distancia: number) => Number((1 - distancia * 2 * 0.85).toFixed(3));
  return { antes: v <= 0.5 ? 1 : tenue(v - 0.5), ahora: v >= 0.5 ? 1 : tenue(0.5 - v) };
}

export function textoDeMezcla(mezcla: number, antes: Lado | null, ahora: Lado | null): string {
  if (mezcla <= 0) return `Antes: solo ${antes?.rotulo.toLowerCase() ?? "la referencia"}`;
  if (mezcla >= 100) return `Ahora: solo ${ahora?.rotulo.toLowerCase() ?? "la prueba elegida"}`;
  if (mezcla === 50) return "Antes y ahora superpuestas";
  return mezcla < 50 ? "Se resalta el antes" : "Se resalta el ahora";
}

function Lectura({ nombre, lado, vacio = "Sin prueba que mostrar" }: { nombre: "Antes" | "Ahora"; lado: Lado | null; vacio?: string }) {
  return (
    <div role="group" aria-label={lado ? `${nombre}: ${lado.rotulo}` : nombre} className="pulso-lectura">
      <p className="pulso-rotulo">
        <span className={`pulso-trazo pulso-trazo-${nombre === "Antes" ? "antes" : "ahora"}`} aria-hidden="true" />
        {nombre}
      </p>
      {lado === null ? (
        <p className="pulso-lectura-vacia">{vacio}</p>
      ) : lado.f0_hz === null ? (
        <p className="pulso-lectura-vacia">Sin frecuencia</p>
      ) : (
        <p className="pulso-lectura-valor num">
          <span className="pulso-cifra">{hz(lado.f0_hz)}</span>
          <span className="pulso-resto">{lado.incertidumbre_hz === null ? "Hz" : `± ${hz(lado.incertidumbre_hz)} Hz`}</span>
        </p>
      )}
      {lado && (
        <p className="pulso-nota">
          {lado.f0_hz === null && lado.sinFrecuencia ? `${lado.sinFrecuencia} · ` : ""}
          {lado.rotulo} · {lado.cuando}
          {lado.sintetico ? " · dato sintético" : ""}
        </p>
      )}
    </div>
  );
}

function Curvas({ antes, ahora, mezcla, caida, cerca }: { antes: Lado | null; ahora: Lado | null; mezcla: number; caida: Caida; cerca: boolean }) {
  const { caja, W, H } = useTamano<HTMLDivElement>({ W: 720, H: 220 });
  const lados = [
    { clave: "antes" as const, lado: antes, color: "var(--serie-2)", punteada: true, fila: 1 as const },
    { clave: "ahora" as const, lado: ahora, color: "var(--accent)", punteada: false, fila: 0 as const },
  ].filter((l): l is typeof l & { lado: Lado & { espectro: Espectro } } => l.lado !== null && l.lado.espectro !== null);
  const op = opacidades(mezcla);
  if (lados.length === 0) {
    return (
      <div ref={caja} className="pulso-vacio" style={{ position: "absolute", inset: 0 }}>
        <p>No hay espectro de la torre que dibujar para estas pruebas.</p>
      </div>
    );
  }
  const todas = lados.flatMap((l) => l.lado.espectro.frecuencias_hz);
  const picosHz = lados.map((l) => l.lado.f0_hz).filter((f): f is number => f !== null);
  // De cerca: la banda alrededor de los picos, para que la distancia entre antes y ahora se vea sin leer.
  const acercar = cerca && picosHz.length > 0;
  const fMin = acercar ? Math.max(Math.min(...todas), Math.floor(Math.min(...picosHz) - 1.2)) : Math.min(...todas);
  const fMax = acercar ? Math.min(Math.max(...todas), Math.ceil(Math.max(...picosHz) + 1.2)) : Math.max(...todas);
  const angosto = W < 480;
  const dos = lados.length > 1 && lados.every((l) => l.lado.f0_hz !== null);
  const conCorchete = dos && caida.pct !== null && op.antes === 1 && op.ahora === 1;
  const m = { l: 12, r: 12, t: lados.length > 1 ? 80 : 34, b: 34 };
  const x = (f: number) => m.l + ((f - fMin) / Math.max(1e-9, fMax - fMin)) * (W - m.l - m.r);
  const ticks = (acercar ? [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] : angosto ? [1, 2, 4, 6, 8, 10, 12] : [1, 2, 3, 4, 5, 6, 8, 10, 12]).filter((t) => t >= fMin && t <= fMax);
  const dentro = (f: number) => f >= fMin && f <= fMax;
  return (
    <div ref={caja} style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label="Espectros superpuestos: antes contra ahora" style={{ display: "block", fontFamily: "var(--body)" }}>
        <line x1={m.l} y1={H - m.b} x2={W - m.r} y2={H - m.b} stroke="var(--line)" strokeWidth="1.5" />
        {ticks.map((t) => (
          <g key={t}>
            <line x1={x(t)} y1={m.t} x2={x(t)} y2={H - m.b} stroke="var(--tint)" strokeWidth="1" />
            <text x={x(t)} y={H - 10} textAnchor="middle" fontSize="16" fill="var(--text-2)" className="num">
              {t}
            </text>
          </g>
        ))}
        {lados.map(({ clave, lado, color, punteada, fila }) => {
          const e = lado.espectro;
          // Cada curva se dibuja contra su propio máximo: lo que se compara es dónde está el pico, no su altura.
          const tope = Math.max(1e-9, ...e.compensada) * 1.08;
          const y = (v: number) => H - m.b - (v / tope) * (H - m.t - m.b);
          const puntos = e.frecuencias_hz
            .map((f, i) => (dentro(f) ? `${x(f).toFixed(1)},${y(e.compensada[i] ?? 0).toFixed(1)}` : null))
            .filter((p) => p !== null)
            .join(" ");
          const f0 = lado.f0_hz;
          const inc = lado.incertidumbre_hz ?? 0;
          const alFinal = f0 !== null && x(f0) > W - 170;
          return (
            <g key={clave} data-curva={clave} opacity={op[clave]} className="pulso-curva">
              {f0 !== null && inc > 0 && (
                <rect x={x(f0 - inc)} y={m.t - 4} width={Math.max(1, x(f0 + inc) - x(f0 - inc))} height={H - m.b - m.t + 4} fill={color} fillOpacity="0.14" />
              )}
              <polyline fill="none" stroke={color} strokeWidth={punteada ? 2.5 : 3} strokeDasharray={punteada ? "7 4" : undefined} strokeLinejoin="round" points={puntos} />
              {f0 !== null && (
                <>
                  <line x1={x(f0)} y1={m.t - 4} x2={x(f0)} y2={H - m.b} stroke={color} strokeWidth="1.5" strokeDasharray="3 3" />
                  <text
                    x={alFinal ? x(f0) - 6 : x(f0) + 6}
                    y={m.t - 10 - (lados.length > 1 ? (fila === 0 ? 46 : 24) : 0)}
                    textAnchor={alFinal ? "end" : "start"}
                    fontSize="18"
                    fontWeight="600"
                    fill="var(--text)"
                    className="num"
                  >
                    {clave === "antes" ? "Antes" : "Ahora"} {hz(f0)} Hz
                  </text>
                </>
              )}
            </g>
          );
        })}
        {conCorchete && Math.abs(x(picosHz[0]) - x(picosHz[1])) >= 64 && (
          <g data-marca="caida">
            <path
              d={`M${x(picosHz[0]).toFixed(1)} ${m.t - 2} v-8 H${x(picosHz[1]).toFixed(1)} v8`}
              fill="none"
              stroke="var(--text)"
              strokeWidth="1.5"
            />
            <text x={(x(picosHz[0]) + x(picosHz[1])) / 2} y={m.t + 14} textAnchor="middle" fontSize="16" fontWeight="600" fill="var(--text)" className="num" stroke="var(--surface)" strokeWidth="4" paintOrder="stroke">
              {pct(caida.pct as number)} %
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}

// Antes y después: las dos frecuencias en grande, la caída con su incertidumbre, el estado del semáforo con su
// texto exacto, los dos espectros superpuestos y el control que el usuario arrastra entre uno y otro.
export function Comparacion({
  antes,
  ahora,
  caida,
  estado,
  mezcla,
  alMezclar,
  selector,
}: {
  antes: Lado | null;
  ahora: Lado | null;
  caida: Caida;
  estado: EstadoDeEntrada | null;
  mezcla: number;
  alMezclar: (mezcla: number) => void;
  /** Conmutador «comparar contra», si hay más de una referencia posible. */
  selector?: ReactNode;
}) {
  const misma = antes !== null && ahora !== null && antes.medicionId === ahora.medicionId;
  const comparable = antes !== null && ahora !== null && !misma;
  const texto = textoDeMezcla(mezcla, antes, ahora);
  const [cerca, setCerca] = useState(true);
  // El semáforo solo acompaña a una caída medida; en gris dice por qué no la hay («Sin línea base»…).
  const conChip = estado !== null && (caida.pct !== null || estado.color === "gris");
  return (
    <div className="pulso-comparacion" role="region" aria-label="Antes y después">
      <div className="pulso-lecturas">
        <Lectura nombre="Antes" lado={misma ? null : antes} vacio={misma ? "Es esta misma prueba" : "Sin prueba de referencia"} />
        <Lectura nombre="Ahora" lado={ahora} />
        <div role="group" aria-label={caida.rotulo} className="pulso-lectura">
          <p className="pulso-rotulo">{caida.rotulo}</p>
          {caida.pct === null ? (
            <p className="pulso-lectura-vacia">no medida</p>
          ) : (
            <p className="pulso-lectura-valor num" title="100 · (antes − ahora) / antes; ± incertidumbre propagada de las dos pruebas (1 sigma). Calculada por el servidor.">
              <span className="pulso-cifra">{pct(caida.pct)}</span>
              <span className="pulso-resto">{caida.u_pct === null ? "%" : `% ± ${pct(caida.u_pct)}`}</span>
            </p>
          )}
          <div className="pulso-estado">
            {conChip && estado && <ChipEstado color={estado.color} texto={estado.texto} />}
            {caida.pct === null && caida.sinCaida && <span className="pulso-nota">{caida.sinCaida}</span>}
          </div>
        </div>
      </div>

      {estado?.nota && <p className="pulso-aviso">{estado.nota}</p>}

      <div className="pulso-grafica">
        <Curvas antes={misma ? null : antes} ahora={ahora} mezcla={comparable ? mezcla : 100} caida={caida} cerca={cerca} />
      </div>

      <div className="pulso-deslizador">
        <span className="pulso-deslizador-extremo">
          <span className="pulso-trazo pulso-trazo-antes" aria-hidden="true" />
          Antes
        </span>
        <input
          type="range"
          min={0}
          max={100}
          step={5}
          value={comparable ? mezcla : 100}
          disabled={!comparable}
          aria-label="Antes y ahora"
          aria-valuetext={comparable ? texto : "Falta otra prueba para comparar"}
          onChange={(e) => alMezclar(Number(e.target.value))}
        />
        <span className="pulso-deslizador-extremo">
          Ahora
          <span className="pulso-trazo pulso-trazo-ahora" aria-hidden="true" />
        </span>
      </div>
      <div className="pulso-pie">
        <span>{comparable ? `${texto}.` : misma ? "Es la misma prueba: falta una segunda para comparar." : "Falta una prueba de referencia para comparar."}</span>
        <Conmutador
          etiqueta="Banda del espectro"
          valor={cerca ? "cerca" : "toda"}
          alCambiar={(v) => setCerca(v === "cerca")}
          opciones={[
            { valor: "cerca", texto: "De cerca" },
            { valor: "toda", texto: "Toda la banda" },
          ]}
        />
        {selector}
      </div>
      <p className="pulso-nota">
        Eje: frecuencia (Hz); cada curva, contra su propio máximo; la banda de cada pico es su incertidumbre (± 1 sigma). Semáforo contra la línea base, con umbrales de
        demostración, sin calibrar.
      </p>
    </div>
  );
}
