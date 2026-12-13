// Contorno de la CDMX para el landing: sale de web/public/mapa/cdmx.geojson (INEGI, Marco Geoestadístico 2020,
// vía Datos Abiertos CDMX, CC BY 4.0). Aquí solo se proyecta a un plano local y se simplifica para dibujarlo;
// lo usan el dibujo vectorial de respaldo y el relieve de la escena.

export const RUTA_CONTORNO = "/mapa/cdmx.geojson";

export type Punto = [number, number];
export type Contorno = {
  /** Anillo exterior de la ciudad, en unidades del plano (ancho 200, norte arriba). */
  ciudad: Punto[];
  /** Un anillo por alcaldía, en el orden del archivo. */
  alcaldias: Punto[][];
  ancho: number;
  alto: number;
};

type Geometria = { type: string; coordinates: unknown };
type Rasgo = { properties?: { tipo?: string }; geometry?: Geometria };

const ANCHO = 200;

/** Anillo exterior más largo de un Polygon o MultiPolygon. */
function anilloExterior(g: Geometria | undefined): Punto[] {
  if (!g) return [];
  const poligonos = (g.type === "MultiPolygon" ? g.coordinates : [g.coordinates]) as Punto[][][];
  let mejor: Punto[] = [];
  for (const p of poligonos) if (p?.[0] && p[0].length > mejor.length) mejor = p[0];
  return mejor;
}

/** Douglas-Peucker sobre un anillo cerrado. */
export function simplificar(pts: Punto[], tolerancia: number): Punto[] {
  if (pts.length < 5) return pts;
  const conserva = new Uint8Array(pts.length);
  conserva[0] = conserva[pts.length - 1] = 1;
  // Un anillo cerrado empieza y termina en el mismo punto: se parte por el vértice más lejano para tener cuerda.
  let lejos = 0;
  let dLejos = 0;
  pts.forEach((q, i) => {
    const d = Math.hypot(q[0] - pts[0][0], q[1] - pts[0][1]);
    if (d > dLejos) {
      dLejos = d;
      lejos = i;
    }
  });
  conserva[lejos] = 1;
  const pila: [number, number][] = lejos > 0 && lejos < pts.length - 1 ? [[0, lejos], [lejos, pts.length - 1]] : [[0, pts.length - 1]];
  while (pila.length) {
    const [a, b] = pila.pop()!;
    const [ax, ay] = pts[a];
    const dx = pts[b][0] - ax;
    const dy = pts[b][1] - ay;
    const largo = Math.hypot(dx, dy) || 1;
    let peor = 0;
    let cual = -1;
    for (let i = a + 1; i < b; i++) {
      const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / largo;
      if (d > peor) {
        peor = d;
        cual = i;
      }
    }
    if (peor > tolerancia && cual > 0) {
      conserva[cual] = 1;
      pila.push([a, cual], [cual, b]);
    }
  }
  return pts.filter((_, i) => conserva[i]);
}

/** Proyecta el GeoJSON a un plano de 200 unidades de ancho con el norte arriba. Devuelve null si no trae la ciudad. */
export function proyectar(geojson: unknown, tolerancia = 0.35): Contorno | null {
  const rasgos = (geojson as { features?: Rasgo[] } | null)?.features;
  if (!Array.isArray(rasgos)) return null;
  const ciudadLL = anilloExterior(rasgos.find((r) => r.properties?.tipo === "contorno")?.geometry);
  const alcaldiasLL = rasgos.filter((r) => r.properties?.tipo === "alcaldia").map((r) => anilloExterior(r.geometry));
  if (ciudadLL.length < 4 || alcaldiasLL.length === 0) return null;
  let o = Infinity;
  let e = -Infinity;
  let s = Infinity;
  let n = -Infinity;
  for (const [lon, lat] of ciudadLL) {
    o = Math.min(o, lon);
    e = Math.max(e, lon);
    s = Math.min(s, lat);
    n = Math.max(n, lat);
  }
  const cos = Math.cos((((s + n) / 2) * Math.PI) / 180);
  const k = ANCHO / ((e - o) * cos);
  const plano = (anillo: Punto[]): Punto[] => {
    const pts = anillo.map(([lon, lat]): Punto => [(lon - o) * cos * k, (n - lat) * k]);
    const simple = simplificar(pts, tolerancia);
    // sin el punto de cierre repetido
    const [x0, y0] = simple[0];
    const [x1, y1] = simple[simple.length - 1];
    return Math.hypot(x0 - x1, y0 - y1) < 1e-6 ? simple.slice(0, -1) : simple;
  };
  return {
    ciudad: plano(ciudadLL),
    alcaldias: alcaldiasLL.filter((a) => a.length >= 4).map(plano),
    ancho: ANCHO,
    alto: (n - s) * k,
  };
}

export function trazo(anillo: Punto[]): string {
  return anillo.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("") + "Z";
}

export function dentro(anillo: Punto[], x: number, y: number): boolean {
  let d = false;
  for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
    const [xi, yi] = anillo[i];
    const [xj, yj] = anillo[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d;
  }
  return d;
}

/** Puntos de la ilustración, en unidades del plano. El único edificio medido es la maqueta; los demás son simulados. */
export const TORRE_A: Punto = [103, 92];
export const SIMULADOS: { nombre: string; en: Punto }[] = [
  { nombre: "Edificio simulado 07", en: [156, 118] },
  { nombre: "Edificio simulado 12", en: [93, 143] },
  { nombre: "Edificio simulado 19", en: [113, 40] },
];
