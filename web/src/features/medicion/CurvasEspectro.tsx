import type { Espectro } from "../../lib/datos";
import { COLOR_SERIE, type Serie } from "../../lib/ui";
import { useTamano } from "./lienzo";

type Pico = { f: number; rotulo: string; estilo: Serie["estilo"]; fila: 0 | 1 };

// Espectro medido: curva cruda (con el movimiento de la cámara) contra compensada, con los picos rotulados en Hz.
export function CurvasEspectro({ espectro, picos }: { espectro: Espectro; picos: Pico[] }) {
  const { caja, W, H } = useTamano<HTMLDivElement>({ W: 800, H: 220 });
  const fs = espectro.frecuencias_hz;
  const fMin = fs[0] ?? 0.5;
  const fMax = fs.at(-1) ?? 12;
  const angosto = W < 480;
  const visibles = angosto ? picos.filter((p) => p.fila === 0) : picos;
  const dosFilas = visibles.some((p) => p.fila === 1);
  const m = { l: 16, r: 16, t: dosFilas ? 58 : 36, b: 36 };
  const yMax = Math.max(1e-9, ...espectro.cruda, ...espectro.compensada) * 1.1;
  const x = (f: number) => m.l + ((f - fMin) / Math.max(1e-9, fMax - fMin)) * (W - m.l - m.r);
  const y = (v: number) => H - m.b - (v / yMax) * (H - m.t - m.b);
  const ticks = (angosto ? [1, 2, 4, 6, 8, 10, 12] : [1, 2, 3, 4, 5, 6, 8, 10, 12]).filter((t) => t >= fMin && t <= fMax);
  const linea = (valores: number[]) => fs.map((f, i) => `${x(f).toFixed(1)},${y(valores[i] ?? 0).toFixed(1)}`).join(" ");
  return (
    <div ref={caja} style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width={W}
        height={H}
        role="img"
        aria-label="Espectro de vibración: curva cruda contra compensada"
        style={{ display: "block", fontFamily: "var(--body)" }}
      >
        <line x1={m.l} y1={H - m.b} x2={W - m.r} y2={H - m.b} stroke="var(--line)" strokeWidth="1.5" />
        {ticks.map((t) => (
          <g key={t}>
            <line x1={x(t)} y1={m.t} x2={x(t)} y2={H - m.b} stroke="var(--tint)" strokeWidth="1" />
            <text x={x(t)} y={H - 10} textAnchor="middle" fontSize="16" fill="var(--text-2)" className="num">
              {t}
            </text>
          </g>
        ))}
        <polyline fill="none" stroke={COLOR_SERIE.punteada} strokeWidth="2" strokeDasharray="6 5" points={linea(espectro.cruda)} />
        <polyline fill="none" stroke={COLOR_SERIE.accent} strokeWidth="3" points={linea(espectro.compensada)} />
        {visibles.map((p) => {
          const alFinal = x(p.f) > W - 140;
          return (
            <g key={p.rotulo}>
              <line x1={x(p.f)} y1={m.t - 4} x2={x(p.f)} y2={H - m.b} stroke={COLOR_SERIE[p.estilo]} strokeWidth="1.5" strokeDasharray="3 3" />
              <text
                x={alFinal ? x(p.f) - 6 : x(p.f) + 6}
                y={m.t - 10 - (dosFilas && p.fila === 0 ? 22 : 0)}
                textAnchor={alFinal ? "end" : "start"}
                fontSize="18"
                fontWeight="600"
                fill="var(--text)"
                className="num"
              >
                {p.rotulo}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
