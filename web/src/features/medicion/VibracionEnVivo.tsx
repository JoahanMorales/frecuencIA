import type { NodoProgreso } from "../../lib/datos";
import { COLOR_SERIE } from "../../lib/ui";
import { useTamano } from "./lienzo";

// Desplazamiento horizontal de cada piso mientras se mide (`nodo_progreso`): un carril por piso, el más alto arriba.
export function VibracionEnVivo({ historia, duracionS }: { historia: NodoProgreso[]; duracionS: number }) {
  const { caja, W, H } = useTamano<HTMLDivElement>({ W: 800, H: 220 });
  const pisos = historia.at(-1)?.por_piso_px.length ?? 0;
  const m = { l: 76, r: 16, t: 8, b: 8 };
  const t0 = historia[0]?.t_s ?? 0;
  const amplitud = Math.max(0.05, ...historia.flatMap((h) => h.por_piso_px.map(Math.abs)));
  const carril = (H - m.t - m.b) / Math.max(1, pisos);
  const x = (t: number) => m.l + ((t - t0) / Math.max(1, duracionS)) * (W - m.l - m.r);
  // Piso 1 abajo: el carril 0 es el del piso más alto.
  const centro = (i: number) => m.t + carril * (pisos - 1 - i) + carril / 2;
  const y = (i: number, v: number) => centro(i) - (v / amplitud) * (carril / 2 - 4);
  return (
    <div ref={caja} style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width={W}
        height={H}
        role="img"
        aria-label="Vibración en vivo de cada piso"
        style={{ display: "block", fontFamily: "var(--body)" }}
      >
        {Array.from({ length: pisos }, (_, i) => (
          <g key={i}>
            <line x1={m.l} y1={centro(i)} x2={W - m.r} y2={centro(i)} stroke="var(--tint)" strokeWidth="1" />
            <text x={0} y={centro(i) + 6} fontSize="16" fill="var(--text-2)">
              Piso {i + 1}
            </text>
            <polyline
              fill="none"
              stroke={i === pisos - 1 ? COLOR_SERIE.accent : COLOR_SERIE.texto}
              strokeWidth={i === pisos - 1 ? 3 : 2}
              points={historia.map((h) => `${x(h.t_s).toFixed(1)},${y(i, h.por_piso_px[i] ?? 0).toFixed(1)}`).join(" ")}
            />
          </g>
        ))}
      </svg>
    </div>
  );
}
