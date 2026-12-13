// Vista 3D de la ciudad: los edificios reales del centro extruidos a su altura, en grafito sobre
// fondo oscuro (las torres más altas tiran al color de la marca), con calles, parques y agua.
// Los edificios reales nunca llevan color de semáforo: ese es solo de los marcadores.
// Las huellas y alturas son locales (`web/public/mapa/edificios-centro.json`, de `scripts/alturas_centro.py`).
// MapLibre GL se carga en tiempo de ejecución (versión fija, con integridad) y calles, parques y agua
// vienen de OpenFreeMap: necesita internet y WebGL. Si algo falta, el centro de mando usa el mapa plano.

export const VERSION_MAPLIBRE = "5.24.1";
const BASE = `https://unpkg.com/maplibre-gl@${VERSION_MAPLIBRE}/dist/maplibre-gl`;
const INTEGRIDAD_JS = "sha384-nXMl9YiLoSG5KBPTFgvxVuIqQQcqIvo0bFrvoEaGJC6r7IibIzF1S36Zbf/sKBtL";
const INTEGRIDAD_CSS = "sha384-uTttxo/aOKbdE5RlD/SPzSDoDmNvGlUYPjONi2MN/b7c9HPSvW07OIuyP7uL6jxK";
export const TESELAS_VECTORIALES = "https://tiles.openfreemap.org/planet";
export const ESPERA_CARGA_MS = 10_000;

export const ZOCALO: [number, number] = [-99.1332, 19.4326];
// Vista de barrio: se leen las manzanas y las alturas a la vez, con el horizonte fuera del cuadro.
export const CAMARA = { zoom: 16.2, pitch: 58, bearing: -24 } as const;
export const RUTA_EDIFICIOS = "/mapa/edificios-centro.json";
export const ATRIBUCION_3D =
  "Alturas estimadas: Open Buildings 2.5D Temporal 2023, Google Research (CC BY 4.0) · Huellas: Overture Maps (ODbL, CC BY 4.0)";

/** Un edificio del archivo local: altura en metros (null = sin dato), origen del dato y sus anillos. */
export type EdificioCompacto = [number | null, "osm" | "ob" | null, number[][]];
export type EdificiosCompactos = { zona: [number, number, number, number]; edificios: EdificioCompacto[] };
export type ColeccionEdificios = {
  type: "FeatureCollection";
  features: { type: "Feature"; properties: { h: number | null }; geometry: { type: "Polygon"; coordinates: [number, number][][] } }[];
};
export const SIN_EDIFICIOS: ColeccionEdificios = { type: "FeatureCollection", features: [] };

/**
 * Pasa el formato compacto a GeoJSON. Cada anillo es una lista plana de enteros en millonésimas de grado:
 * el primer punto respecto a la esquina suroeste de la zona y cada uno de los demás respecto al anterior.
 */
export function decodificarEdificios(doc: EdificiosCompactos): ColeccionEdificios {
  const [oeste, sur] = doc.zona;
  return {
    type: "FeatureCollection",
    features: doc.edificios.map(([h, , anillos]) => ({
      type: "Feature",
      properties: { h },
      geometry: {
        type: "Polygon",
        coordinates: anillos.map((plano) => {
          const puntos: [number, number][] = [];
          let x = 0;
          let y = 0;
          for (let i = 0; i + 1 < plano.length; i += 2) {
            x += plano[i];
            y += plano[i + 1];
            puntos.push([oeste + x / 1e6, sur + y / 1e6]);
          }
          return puntos;
        }),
      },
    })),
  };
}

/** Descarga los edificios locales con su altura. */
export async function cargarEdificios(): Promise<ColeccionEdificios> {
  const r = await fetch(RUTA_EDIFICIOS);
  if (!r.ok) throw new Error(`edificios: ${r.status}`);
  return decodificarEdificios((await r.json()) as EdificiosCompactos);
}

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
  easeTo?(opciones: Record<string, unknown>): void;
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

/** La paleta del mapa: los tokens de la app, salvo el techo, que se aclara con blanco en cualquier tema. */
export function paletaDelMapa(): Paleta {
  return { ...paletaDeTokens(), superficie: "#ffffff" }; // design-lint: ok
}

// Altura real en metros. Un edificio sin dato en ninguna fuente se dibuja como una losa baja: no se le supone altura.
const ALTURA = ["coalesce", ["get", "h"], 3];
const GROSOR_TECHO_M = 0.8;
// Con toda la ciudad en cuadro los edificios serían ruido de pixeles: se dibujan desde la vista de colonia.
const ZOOM_EDIFICIOS = 13.2;
// Colores del terreno: no son tokens de la app porque solo existen dentro del mapa.
// Mapa nocturno: grafito sobre casi negro, como la navegación de un tablero de auto. Sobre este fondo
// los únicos colores vivos son los del semáforo en los marcadores.
const SUELO = "#0d0f13"; // design-lint: ok
const MURO_BAJO = "#23272e"; // design-lint: ok
const MURO = "#2c313a"; // design-lint: ok
const MURO_ALTO = "#3d4553"; // design-lint: ok
const HUELLA_LEJANA = "#191c21"; // design-lint: ok
const CALLE = "#292d35"; // design-lint: ok
const AVENIDA = "#3b424e"; // design-lint: ok
const VEGETACION = "#16261d"; // design-lint: ok
const AGUA = "#0f2536"; // design-lint: ok
const BRUMA = "#0d0f13"; // design-lint: ok
const SOMBRA = "#08090b"; // design-lint: ok
const anchoCalle = (k: number) => ["interpolate", ["exponential", 1.6], ["zoom"], 11, 0.5 * k, 14, 2.5 * k, 16, 9 * k, 18, 26 * k];

/** Estilo de MapLibre: la ciudad de noche en grafito, techos apenas más claros y bruma oscura al fondo. */
export function estiloCiudad(p: Paleta) {
  const teselas = (capa: string) => ({ source: "ciudad", "source-layer": capa });
  const calles = { type: "line", ...teselas("transportation"), filter: ["!=", ["get", "class"], "rail"], layout: { "line-cap": "round", "line-join": "round" } };
  return {
    version: 8,
    // Luz suave y de lado: las caras se distinguen sin que ninguna quede oscura.
    light: { anchor: "map", position: [1.5, 215, 55], intensity: 0.6 },
    // Bruma hacia el fondo: los edificios lejanos se funden con el suelo en vez de volverse ruido.
    sky: { "sky-color": BRUMA, "horizon-color": BRUMA, "fog-color": BRUMA, "fog-ground-blend": 0.45, "horizon-fog-blend": 0.9, "sky-horizon-blend": 1, "atmosphere-blend": 0 },
    sources: {
      ciudad: { type: "vector", url: TESELAS_VECTORIALES },
      edificios: { type: "geojson", data: SIN_EDIFICIOS, tolerance: 0.2 },
    },
    layers: [
      { id: "fondo", type: "background", paint: { "background-color": SUELO } },
      { id: "vegetacion", type: "fill", ...teselas("landcover"), filter: ["in", ["get", "class"], ["literal", ["grass", "wood"]]], paint: { "fill-color": VEGETACION } },
      // La capa `park` de las teselas son zonas protegidas (todo el Centro Histórico es una): no se pinta.
      { id: "canchas", type: "fill", ...teselas("landuse"), filter: ["in", ["get", "class"], ["literal", ["pitch", "stadium", "cemetery"]]], paint: { "fill-color": VEGETACION } },
      { id: "agua", type: "fill", ...teselas("water"), paint: { "fill-color": AGUA } },
      { id: "calles", ...calles, paint: { "line-color": CALLE, "line-width": anchoCalle(1.5) } },
      {
        id: "avenidas",
        ...calles,
        filter: ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary", "secondary"]]],
        paint: { "line-color": AVENIDA, "line-width": anchoCalle(1.8) },
      },
      // Fuera de la zona con alturas medidas la ciudad sigue, pero plana: sin altura no se levanta nada.
      { id: "huellas", type: "fill", ...teselas("building"), minzoom: ZOOM_EDIFICIOS, paint: { "fill-color": HUELLA_LEJANA } },
      // Sombra de contacto: la huella apenas corrida y casi del color del suelo. Asienta el edificio sin manchar.
      {
        id: "sombras",
        type: "fill",
        source: "edificios",
        minzoom: 14.5,
        paint: {
          "fill-color": SOMBRA,
          "fill-translate": ["interpolate", ["exponential", 2], ["zoom"], 14.5, ["literal", [1, -0.7]], 16, ["literal", [3, -2]], 18, ["literal", [12, -8]]],
          "fill-translate-anchor": "map",
        },
      },
      {
        id: "muros",
        type: "fill-extrusion",
        source: "edificios",
        minzoom: ZOOM_EDIFICIOS,
        paint: {
          "fill-extrusion-color": ["interpolate", ["linear"], ALTURA, 0, MURO_BAJO, 25, MURO, 90, MURO_ALTO, 400, p.marca],
          "fill-extrusion-height": ALTURA,
          // El degradado vertical oscurece apenas la base: asienta cada edificio sin dibujarle una sombra.
          "fill-extrusion-vertical-gradient": true,
        },
      },
      {
        id: "techos",
        type: "fill-extrusion",
        source: "edificios",
        minzoom: ZOOM_EDIFICIOS,
        paint: {
          // La tapa es del color de la superficie, casi transparente: aclara el techo y le marca el borde.
          "fill-extrusion-color": p.superficie,
          "fill-extrusion-opacity": 0.2,
          "fill-extrusion-height": ["+", ALTURA, GROSOR_TECHO_M],
          "fill-extrusion-base": ALTURA,
          "fill-extrusion-vertical-gradient": false,
        },
      },
    ],
  };
}
