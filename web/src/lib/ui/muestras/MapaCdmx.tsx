import { useEffect, useState } from "react";

import { FormaEstadoG, type ColorEstado } from "../estado";

// Mapa SVG de la CDMX con el contorno local (web/public/mapa/cdmx.geojson, PU-006). Sirve sin internet.
// La pantalla real (PU-020) usa Leaflet con teselas de OpenStreetMap y este contorno como respaldo.
type Anillo = [number, number][];
type Geo = { features: { properties: { tipo?: string; nombre?: string }; geometry: { type: string; coordinates: unknown } }[] };

export type PuntoMapa = { id: string; lat: number; lon: number; color: ColorEstado; nombre: string; destacado?: boolean };

const CAJA = { oeste: -99.37, este: -98.94, sur: 19.04, norte: 19.6 };
const COS = Math.cos((19.4 * Math.PI) / 180);

function proyectar(lon: number, lat: number, W: number, H: number): [number, number] {
  const ancho = (CAJA.este - CAJA.oeste) * COS;
  const alto = CAJA.norte - CAJA.sur;
  const s = Math.min(W / ancho, H / alto);
  const ox = (W - ancho * s) / 2;
  const oy = (H - alto * s) / 2;
  return [ox + (lon - CAJA.oeste) * COS * s, oy + (CAJA.norte - lat) * s];
}

function anillos(g: Geo["features"][number]["geometry"]): Anillo[] {
  if (g.type === "Polygon") return g.coordinates as Anillo[];
  if (g.type === "MultiPolygon") return (g.coordinates as Anillo[][]).flat();
  return [];
}

export function MapaCdmx({ puntos, alAbrir }: { puntos: PuntoMapa[]; alAbrir?: (id: string) => void }) {
  const [geo, setGeo] = useState<Geo | null>(null);
  const [falla, setFalla] = useState(false);
  useEffect(() => {
    fetch("/mapa/cdmx.geojson")
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setGeo)
      .catch(() => setFalla(true));
  }, []);
  const W = 900;
  const H = 640;
  return (
    <div className="relative h-full w-full overflow-hidden" style={{ background: "var(--tint)", borderRadius: "var(--radius-md)", border: "1px solid var(--line)" }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" role="img" aria-label="Mapa de la Ciudad de México con los edificios monitoreados">
        {geo?.features.map((f, i) =>
          anillos(f.geometry).map((a, j) => (
            <path
              key={`${i}-${j}`}
              d={"M" + a.map(([lon, lat]) => proyectar(lon, lat, W, H).map((v) => v.toFixed(1)).join(",")).join("L") + "Z"}
              fill={f.properties.tipo === "contorno" ? "none" : "var(--surface)"}
              stroke="var(--line)"
              strokeWidth={f.properties.tipo === "contorno" ? 2.5 : 1}
            />
          )),
        )}
        {puntos.map((p) => {
          const [x, y] = proyectar(p.lon, p.lat, W, H);
          const t = p.destacado ? 34 : 24;
          return (
            <g
              key={p.id}
              transform={`translate(${x - t / 2},${y - t / 2})`}
              onClick={() => alAbrir?.(p.id)}
              style={{ cursor: alAbrir ? "pointer" : undefined }}
            >
              <title>{p.nombre}</title>
              <circle cx={t / 2} cy={t / 2} r={t / 2 + 4} fill="var(--surface)" stroke={p.destacado ? "var(--text)" : "var(--line)"} strokeWidth={p.destacado ? 2 : 1} />
              <g transform={`scale(${t / 14})`}>
                <FormaEstadoG color={p.color} />
              </g>
            </g>
          );
        })}
      </svg>
      {falla && (
        <p className="absolute left-3 top-3 m-0" style={{ fontSize: 16, background: "var(--surface)", padding: "4px 8px", borderRadius: 4 }}>
          No se pudo cargar el contorno local de la ciudad.
        </p>
      )}
      <p className="absolute bottom-2 right-3 m-0" style={{ fontSize: 16, color: "var(--text-2)", background: "var(--surface)", padding: "2px 6px", borderRadius: 4, maxWidth: "calc(100% - 24px)" }}>
        Límites de alcaldías:{" "}
        <a href="https://datos.cdmx.gob.mx/dataset/alcaldias" style={{ color: "var(--text-2)" }}>
          INEGI, Marco Geoestadístico 2020, vía Datos Abiertos CDMX (CC BY 4.0), simplificados
        </a>
      </p>
    </div>
  );
}
