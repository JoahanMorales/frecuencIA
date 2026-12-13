// Vista 3D de la ciudad: edificios reales de OpenStreetMap extruidos, muros en el morado de la marca
// y techos claros. Los edificios reales nunca llevan color de semáforo: ese es solo de los marcadores.
// MapLibre GL se carga en tiempo de ejecución (versión fija, con integridad) y las teselas vectoriales
// vienen de OpenFreeMap: necesita internet y WebGL. Si algo falta, el centro de mando usa el mapa plano.

export const VERSION_MAPLIBRE = "5.24.1";
const BASE = `https://unpkg.com/maplibre-gl@${VERSION_MAPLIBRE}/dist/maplibre-gl`;
const INTEGRIDAD_JS = "sha384-nXMl9YiLoSG5KBPTFgvxVuIqQQcqIvo0bFrvoEaGJC6r7IibIzF1S36Zbf/sKBtL";
const INTEGRIDAD_CSS = "sha384-uTttxo/aOKbdE5RlD/SPzSDoDmNvGlUYPjONi2MN/b7c9HPSvW07OIuyP7uL6jxK";
export const TESELAS_VECTORIALES = "https://tiles.openfreemap.org/planet";
export const ESPERA_CARGA_MS = 10_000;

export const ZOCALO: [number, number] = [-99.1332, 19.4326];
// Inclinación moderada: el horizonte queda fuera del cuadro, donde los edificios lejanos se verían como ruido.
export const CAMARA = { zoom: 16.4, pitch: 50, bearing: -30 } as const;
export const ATRIBUCION_3D = "Alturas de edificios aproximadas";

// Lo mínimo de MapLibre GL que usa la vista: así las pruebas pueden dar un doble.
export type Punto = { x: number; y: number };
export interface Mapa {
  on(evento: string, alOcurrir: (e?: unknown) => void): void;
  off(evento: string, alOcurrir: (e?: unknown) => void): void;
  addControl(control: unknown, posicion?: string): void;
  addSource(id: string, fuente: unknown): void;
  getSource(id: string): { setData(datos: unknown): void } | undefined;
  addLayer(capa: unknown, antesDe?: string): void;
  project(lngLat: [number, number]): Punto;
  fitBounds(limites: [[number, number], [number, number]], opciones: Record<string, unknown>): void;
  jumpTo(opciones: Record<string, unknown>): void;
  remove(): void;
}
export interface MarcadorGl {
  setLngLat(lngLat: [number, number]): MarcadorGl;
  setOffset(desplazamiento: [number, number]): MarcadorGl;
  addTo(mapa: Mapa): MarcadorGl;
  remove(): void;
}
export interface MapLibre {
  Map: new (opciones: Record<string, unknown>) => Mapa;
  Marker: new (opciones: { element: HTMLElement; anchor?: string }) => MarcadorGl;
  NavigationControl: new (opciones?: Record<string, unknown>) => unknown;
  AttributionControl: new (opciones?: Record<string, unknown>) => unknown;
}

let webgl: boolean | null = null;

export function soportaWebGL(): boolean {
  if (webgl === null) {
    try {
      webgl = typeof WebGL2RenderingContext !== "undefined" && document.createElement("canvas").getContext("webgl2") != null;
    } catch {
      webgl = false;
    }
  }
  return webgl;
}

let cargando: Promise<MapLibre> | null = null;

/** Carga MapLibre GL una sola vez. Rechaza si no hay red o si tarda más de `ESPERA_CARGA_MS`. */
export function cargarMapLibre(): Promise<MapLibre> {
  const global = window as unknown as { maplibregl?: MapLibre };
  if (global.maplibregl) return Promise.resolve(global.maplibregl);
  cargando ??= new Promise<MapLibre>((resolver, rechazar) => {
    const fallar = (motivo: string) => {
      cargando = null;
      rechazar(new Error(motivo));
    };
    const reloj = setTimeout(() => fallar("MapLibre GL tardó demasiado en cargar"), ESPERA_CARGA_MS);
    const estilos = document.createElement("link");
    estilos.rel = "stylesheet";
    estilos.href = `${BASE}.css`;
    estilos.integrity = INTEGRIDAD_CSS;
    estilos.crossOrigin = "anonymous";
    const guion = document.createElement("script");
    guion.src = `${BASE}.js`;
    guion.integrity = INTEGRIDAD_JS;
    guion.crossOrigin = "anonymous";
    guion.onload = () => {
      clearTimeout(reloj);
      if (global.maplibregl) resolver(global.maplibregl);
      else fallar("MapLibre GL no quedó disponible");
    };
    guion.onerror = () => {
      clearTimeout(reloj);
      fallar("No se pudo cargar MapLibre GL");
    };
    document.head.append(estilos, guion);
  });
  return cargando;
}

type Rgb = [number, number, number];

function aRgb(color: string): Rgb | null {
  const m = /^#([0-9a-f]{6})$/i.exec(color.trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [n >> 16, (n >> 8) & 255, n & 255];
}

/** Mezcla `a` con `b`: 0 es `a`, 1 es `b`. */
export function mezclar(a: string, b: string, cuanto: number): string {
  const x = aRgb(a);
  const y = aRgb(b);
  if (!x || !y) return a;
  const c = x.map((v, i) => Math.round(v + (y[i] - v) * cuanto));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

export type Paleta = { marca: string; superficie: string; fondo: string; tinte: string; linea: string; texto: string };

/** Los colores salen de los tokens de la app: el mapa no trae una paleta propia. */
export function paletaDeTokens(): Paleta {
  const estilo = getComputedStyle(document.documentElement);
  const token = (nombre: string) => estilo.getPropertyValue(nombre).trim();
  return {
    marca: token("--accent"),
    superficie: token("--surface"),
    fondo: token("--bg"),
    tinte: token("--tint"),
    linea: token("--line"),
    texto: token("--text"),
  };
}

// Las teselas dan `render_height` en metros; sin dato real traen un valor por omisión muy bajo.
// A esos se les pone la altura de un edificio de cuatro niveles: por eso la atribución dice «aproximadas».
const ALTURA = ["case", [">", ["coalesce", ["get", "render_height"], 0], 6], ["get", "render_height"], 14];
const GROSOR_TECHO_M = 1.2;

/** Estilo de MapLibre: suelo claro, muros en el color de la marca y una tapa clara como techo. */
export function estiloCiudad(p: Paleta) {
  const edificios = { source: "ciudad", "source-layer": "building" };
  return {
    version: 8,
    // Luz suave: los muros conservan el color de la marca en vez de irse a negro en las caras en sombra.
    light: { anchor: "viewport", intensity: 0.45 },
    sources: { ciudad: { type: "vector", url: TESELAS_VECTORIALES } },
    layers: [
      { id: "fondo", type: "background", paint: { "background-color": mezclar(p.fondo, p.superficie, 0.5) } },
      { id: "parques", type: "fill", source: "ciudad", "source-layer": "park", paint: { "fill-color": p.tinte } },
      { id: "agua", type: "fill", source: "ciudad", "source-layer": "water", paint: { "fill-color": p.linea } },
      {
        id: "calles",
        type: "line",
        source: "ciudad",
        "source-layer": "transportation",
        filter: ["!=", ["get", "class"], "rail"],
        paint: {
          "line-color": mezclar(p.tinte, p.superficie, 0.45),
          "line-width": ["interpolate", ["exponential", 1.6], ["zoom"], 10, 0.4, 13, 1.2, 16, 6, 18, 18],
        },
      },
      { id: "huellas", type: "fill", ...edificios, maxzoom: 13.5, paint: { "fill-color": mezclar(p.marca, p.superficie, 0.45), "fill-opacity": 0.6 } },
      {
        id: "muros",
        type: "fill-extrusion",
        ...edificios,
        minzoom: 13,
        paint: {
          "fill-extrusion-color": ["interpolate", ["linear"], ALTURA, 10, mezclar(p.marca, p.superficie, 0.4), 40, mezclar(p.marca, p.superficie, 0.15), 120, p.marca],
          "fill-extrusion-height": ALTURA,
          "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0],
          "fill-extrusion-vertical-gradient": true,
        },
      },
      {
        id: "techos",
        type: "fill-extrusion",
        ...edificios,
        minzoom: 13,
        paint: {
          "fill-extrusion-color": p.superficie,
          "fill-extrusion-height": ["+", ALTURA, GROSOR_TECHO_M],
          "fill-extrusion-base": ALTURA,
          "fill-extrusion-vertical-gradient": false,
        },
      },
    ],
  };
}
