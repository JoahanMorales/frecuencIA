import { FormaEstadoG } from "../../lib/ui";
import { anillos, type GeoCdmx } from "./geo";
import { ordenDeDibujo, separarEncimados, type Marcador } from "./marcador";

// Mapa sin internet: el contorno local de la CDMX en SVG con los edificios encima.
const CAJA = { oeste: -99.37, este: -98.94, sur: 19.04, norte: 19.6 };
const COS = Math.cos((19.4 * Math.PI) / 180);
const W = 900;
const H = 640;
// Diámetro del marcador más grande (34 + el aro de 4 por lado) y un poco de aire.
const SEPARACION = 46;

function proyectar(lon: number, lat: number): [number, number] {
  const ancho = (CAJA.este - CAJA.oeste) * COS;
  const alto = CAJA.norte - CAJA.sur;
  const s = Math.min(W / ancho, H / alto);
  return [(W - ancho * s) / 2 + (lon - CAJA.oeste) * COS * s, (H - alto * s) / 2 + (CAJA.norte - lat) * s];
}

export function MapaContorno({
  geo,
  marcadores,
  alAbrir,
}: {
  geo: GeoCdmx | null;
  marcadores: Marcador[];
  alAbrir: (id: string) => void;
}) {
  const desplazados = separarEncimados(
    marcadores.map((m) => {
      const [x, y] = proyectar(m.lon, m.lat);
      return { id: m.id, x, y };
    }),
    SEPARACION,
  );
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      width="100%"
      height="100%"
      role="img"
      aria-label="Mapa de la Ciudad de México (contorno local, sin internet) con los edificios monitoreados"
      style={{ display: "block" }}
    >
      {geo?.features.map((f, i) =>
        anillos(f.geometry).map((a, j) => (
          <path
            key={`${i}-${j}`}
            d={"M" + a.map(([lon, lat]) => proyectar(lon, lat).map((v) => v.toFixed(1)).join(",")).join("L") + "Z"}
            fill={f.properties.tipo === "contorno" ? "none" : "var(--surface)"}
            stroke="var(--line)"
            strokeWidth={f.properties.tipo === "contorno" ? 2.5 : 1}
          />
        )),
      )}
      {[...marcadores].sort(ordenDeDibujo).map((m) => {
        const [x0, y0] = proyectar(m.lon, m.lat);
        const [dx, dy] = desplazados.get(m.id) ?? [0, 0];
        const x = x0 + dx;
        const y = y0 + dy;
        const t = m.destacado ? 34 : 24;
        return (
          <g
            key={m.id}
            role="button"
            tabIndex={0}
            aria-label={m.etiqueta}
            data-estado={m.color}
            transform={`translate(${(x - t / 2).toFixed(1)},${(y - t / 2).toFixed(1)})`}
            onClick={() => alAbrir(m.id)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                alAbrir(m.id);
              }
            }}
            style={{ cursor: "pointer" }}
          >
            <title>{m.etiqueta}</title>
            <circle
              cx={t / 2}
              cy={t / 2}
              r={t / 2 + 4}
              fill="var(--surface)"
              stroke={m.destacado ? "var(--text)" : "var(--line)"}
              strokeWidth={m.destacado ? 2 : 1}
              strokeDasharray={m.simulado ? "3 3" : undefined}
            />
            <g transform={`scale(${t / 14})`}>
              <FormaEstadoG color={m.color} />
            </g>
          </g>
        );
      })}
    </svg>
  );
}
