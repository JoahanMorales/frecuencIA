import type { ReactNode } from "react";

// Envoltura de gráfica: título, unidades, origen de los datos y leyenda de series.
// Las features ponen dentro su gráfica (uPlot o SVG). Rótulos ≥ 16 px a 1280 (proyector).
export type Serie = { nombre: string; estilo: "accent" | "coral" | "texto" | "punteada" };

export const COLOR_SERIE: Record<Serie["estilo"], string> = {
  accent: "var(--accent)",
  coral: "var(--coral)",
  texto: "var(--text-2)",
  punteada: "var(--text-2)",
};

export function Grafica({
  titulo,
  ejes,
  origen,
  series,
  children,
  alto = 280,
}: {
  titulo: string;
  ejes: string;
  origen: string;
  series: Serie[];
  children: ReactNode;
  alto?: number;
}) {
  return (
    <figure className="grafica m-0 flex flex-col gap-2">
      <figcaption className="flex flex-wrap items-baseline justify-between gap-2">
        <span style={{ fontSize: 20, fontWeight: 600 }}>{titulo}</span>
        <ul className="m-0 flex list-none flex-wrap gap-4 p-0">
          {series.map((s) => (
            <li key={s.nombre} className="flex items-center gap-2" style={{ fontSize: 16 }}>
              <svg width="22" height="8" aria-hidden="true">
                <line
                  x1="0"
                  y1="4"
                  x2="22"
                  y2="4"
                  stroke={COLOR_SERIE[s.estilo]}
                  strokeWidth="3"
                  strokeDasharray={s.estilo === "punteada" ? "4 3" : undefined}
                />
              </svg>
              {s.nombre}
            </li>
          ))}
        </ul>
      </figcaption>
      <div style={{ height: alto, position: "relative" }}>{children}</div>
      <div className="flex flex-wrap justify-between gap-x-4 gap-y-1" style={{ fontSize: 16, color: "var(--text-2)" }}>
        <span>{ejes}</span>
        <span>{origen}</span>
      </div>
    </figure>
  );
}
