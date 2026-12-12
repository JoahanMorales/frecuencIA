import { useEffect, useRef, useState } from "react";

import { COLOR_SERIE, type Serie } from "../Grafica";

// Gráfica SVG mínima para las muestras (las features usan uPlot). Ejes en Hz, rótulos ≥ 16 px.
export function EspectroSvg({
  curvas,
  picos = [],
  fMax = 12,
}: {
  curvas: { puntos: [number, number][]; estilo: Serie["estilo"] }[];
  picos?: { f: number; rotulo: string; estilo: Serie["estilo"]; ancla?: "start" | "end"; fila?: 0 | 1 }[];
  fMax?: number;
}) {
  const caja = useRef<HTMLDivElement>(null);
  const [tam, setTam] = useState({ W: 800, H: 240 });
  useEffect(() => {
    const el = caja.current;
    if (!el) return;
    const medir = () => setTam({ W: Math.max(200, el.clientWidth), H: Math.max(160, el.clientHeight) });
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  const { W, H } = tam;
  const angosto = W < 480;
  const visibles = angosto ? picos.filter((p) => p.fila !== 1) : picos;
  const dosFilas = visibles.some((p) => p.fila === 1);
  const m = { l: 44, r: 16, t: dosFilas ? 58 : 36, b: 36 };
  const yMax = Math.max(...curvas.flatMap((c) => c.puntos.map((p) => p[1]))) * 1.1;
  const x = (f: number) => m.l + ((f - 0.5) / (fMax - 0.5)) * (W - m.l - m.r);
  const y = (v: number) => H - m.b - (v / yMax) * (H - m.t - m.b);
  const ticks = (W < 480 ? [1, 2, 4, 6, 8, 10, 12] : [1, 2, 3, 4, 5, 6, 8, 10, 12]).filter((t) => t <= fMax);
  return (
    <div ref={caja} style={{ position: "relative", width: "100%", height: "100%", overflow: "hidden" }}>
    <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label="Espectro de vibración" style={{ position: "absolute", inset: 0, display: "block", fontFamily: "var(--body)" }}>
      <line x1={m.l} y1={H - m.b} x2={W - m.r} y2={H - m.b} stroke="var(--line)" strokeWidth="1.5" />
      {ticks.map((t) => (
        <g key={t}>
          <line x1={x(t)} y1={m.t} x2={x(t)} y2={H - m.b} stroke="var(--tint)" strokeWidth="1" />
          <text x={x(t)} y={H - 10} textAnchor="middle" fontSize="16" fill="var(--text-2)" className="num">
            {t}
          </text>
        </g>
      ))}
      {curvas.map((c, i) => (
        <polyline
          key={i}
          fill="none"
          stroke={COLOR_SERIE[c.estilo]}
          strokeWidth={c.estilo === "texto" || c.estilo === "punteada" ? 2 : 3}
          strokeDasharray={c.estilo === "punteada" ? "6 5" : undefined}
          points={c.puntos.map(([f, v]) => `${x(f).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}
        />
      ))}
      {visibles.map((p) => (
        <g key={p.rotulo}>
          <line x1={x(p.f)} y1={m.t - 4} x2={x(p.f)} y2={H - m.b} stroke={COLOR_SERIE[p.estilo]} strokeWidth="1.5" strokeDasharray="3 3" />
          <text x={p.ancla === "end" ? x(p.f) - 6 : x(p.f) + 6} y={m.t - 10 - (p.fila === 1 ? 0 : dosFilas ? 22 : 0)} textAnchor={p.ancla ?? "start"} fontSize="18" fontWeight="600" fill="var(--text)" className="num">
            {p.rotulo}
          </text>
        </g>
      ))}
    </svg>
    </div>
  );
}
