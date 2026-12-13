import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { reiniciarDatosParaPruebas } from "../../lib/datos";
import { separarEncimados } from "./marcador";
import {
  crearFetchDoble,
  EDIFICIO_SIN_LINEA_BASE,
  ESTADO_ROJO,
  EVENTO_ABIERTO,
  ok,
  StreamDoble,
} from "../../lib/datos/dobles";
import type { Edificio, Estado, Prioridad } from "../../lib/datos/tipos";
import { decodificarEdificios, estiloCiudad, mezclar, soportaWebGL, type MapLibre } from "./ciudad3d";
import PantallaMapa from "./PantallaMapa";

const CONTORNO = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { tipo: "contorno", nombre: "Ciudad de México" },
      geometry: { type: "Polygon", coordinates: [[[-99.3, 19.1], [-99.0, 19.1], [-99.0, 19.5], [-99.3, 19.5], [-99.3, 19.1]]] },
    },
  ],
};

const sinTeselas = () => Promise.resolve(false);

function edificio(id: string, nombre: string, estado: Partial<Estado>, extra: Partial<Edificio> = {}): Edificio {
  return {
    ...EDIFICIO_SIN_LINEA_BASE,
    id,
    nombre,
    linea_base_id: "med-base",
    demo_data: false,
    ...extra,
    estado: { ...EDIFICIO_SIN_LINEA_BASE.estado, edificio_id: id, ...estado },
  };
}

function renglon(id: string, nombre: string, color: "rojo" | "amarillo", caida: number, prioridad: number) {
  return {
    prioridad,
    edificio_id: id,
    nombre,
    tipo_uso: "otro" as const,
    demo_data: false,
    color,
    texto: color === "rojo" ? ("Revisar primero" as const) : ("Revisar pronto" as const),
    caida_pct: caida,
    u_pct: 1.7,
    f_base_hz: 4.2,
    incertidumbre_base_hz: 0.05,
    f_actual_hz: 4.2 * (1 - caida / 100),
    incertidumbre_actual_hz: 0.05,
  };
}

beforeEach(() => {
  StreamDoble.reiniciar();
  vi.stubGlobal("EventSource", StreamDoble);
});

afterEach(() => {
  cleanup();
  reiniciarDatosParaPruebas();
  vi.unstubAllGlobals();
});

test("un_estado_rojo_por_el_stream_mueve_el_edificio_al_primer_lugar", async () => {
  const a = edificio("edi-a", "Torre A · maqueta", { color: "amarillo", texto: "Revisar pronto", caida_pct: 8, prioridad: 1 });
  const b = edificio("edi-b", "Torre B · maqueta", { color: "verde", texto: "Sin cambio medible", caida_pct: 1, prioridad: null });
  const antes: Prioridad = { evento_id: EVENTO_ABIERTO.id, orden: [renglon("edi-a", a.nombre, "amarillo", 8, 1)], sin_medir: [] };
  const despues: Prioridad = {
    evento_id: EVENTO_ABIERTO.id,
    orden: [renglon("edi-b", b.nombre, "rojo", 19, 1), renglon("edi-a", a.nombre, "amarillo", 8, 2)],
    sin_medir: [],
  };
  const fetchDoble = crearFetchDoble({
    "GET /api/edificios": ok([a, b]),
    "GET /api/eventos/abierto": ok(EVENTO_ABIERTO),
    [`GET /api/eventos/${EVENTO_ABIERTO.id}/prioridad`]: ok(antes),
    "GET /mapa/cdmx.geojson": ok(CONTORNO),
  });
  vi.stubGlobal("fetch", fetchDoble);

  render(<PantallaMapa probarTeselas={sinTeselas} />);
  const lista = await screen.findByRole("list", { name: "Orden de inspección" });
  await waitFor(() => expect(within(lista).getAllByRole("listitem")[0].textContent).toContain("Torre A · maqueta"));

  fetchDoble.responder(`GET /api/eventos/${EVENTO_ABIERTO.id}/prioridad`, ok(despues));
  act(() =>
    StreamDoble.actual.emitir("estado", { ...ESTADO_ROJO, edificio_id: "edi-b", caida_pct: 19, prioridad: 1 }),
  );

  await waitFor(() => expect(within(lista).getAllByRole("listitem")[0].textContent).toContain("Torre B · maqueta"));
  expect(within(lista).getAllByRole("listitem")[0].textContent).toContain("Revisar primero");
  expect(within(lista).getAllByRole("listitem")[1].textContent).toContain("Torre A · maqueta");
});

test("edificio_sin_linea_base_se_rotula_sin_linea_base", async () => {
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({
      "GET /api/edificios": ok([{ ...EDIFICIO_SIN_LINEA_BASE, demo_data: false }]),
      "GET /api/eventos/abierto": ok(null),
      "GET /mapa/cdmx.geojson": ok(CONTORNO),
    }),
  );

  render(<PantallaMapa probarTeselas={sinTeselas} />);

  const marcador = await screen.findByRole("button", { name: /Torre de prueba · maqueta/ });
  const nombre = marcador.getAttribute("aria-label") ?? "";
  expect(nombre).toContain("Sin línea base");
  // Nunca en verde: un edificio sin línea base no se pinta como «sin cambio».
  expect(nombre).not.toContain("Sin cambio medible");
  expect(marcador.getAttribute("data-estado")).toBe("gris");
  screen.getByRole("button", { name: "Registrar sismo" });
});

test("sin_teselas_se_dibuja_el_contorno_local", async () => {
  const fetchDoble = crearFetchDoble({
    "GET /api/edificios": ok([]),
    "GET /api/eventos/abierto": ok(null),
    "GET /mapa/cdmx.geojson": ok(CONTORNO),
  });
  vi.stubGlobal("fetch", fetchDoble);

  render(<PantallaMapa probarTeselas={sinTeselas} />);

  const mapa = await screen.findByRole("img", { name: /contorno local/i });
  await waitFor(() => expect(mapa.querySelectorAll("path").length).toBeGreaterThan(0));
  expect(fetchDoble.llamadas).toContain("GET /mapa/cdmx.geojson");
  screen.getByText(/INEGI, Marco Geoestadístico 2020/);
  expect(screen.queryByText(/OpenStreetMap/)).toBeNull();
});

test("elementos_simulados_llevan_la_palabra_simulado", async () => {
  const real = edificio("edi-a", "Torre A · maqueta", { color: "rojo", texto: "Revisar primero", caida_pct: 19, prioridad: 1 });
  const sim = edificio(
    "sim-07",
    "Edificio simulado 07",
    { color: "amarillo", texto: "Revisar pronto", caida_pct: 8, prioridad: 2 },
    { demo_data: true, es_maqueta: false },
  );
  const prioridad: Prioridad = {
    evento_id: EVENTO_ABIERTO.id,
    orden: [renglon("edi-a", real.nombre, "rojo", 19, 1), { ...renglon("sim-07", sim.nombre, "amarillo", 8, 2), demo_data: true }],
    sin_medir: [],
  };
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({
      "GET /api/edificios": ok([real, sim]),
      "GET /api/eventos/abierto": ok(EVENTO_ABIERTO),
      [`GET /api/eventos/${EVENTO_ABIERTO.id}/prioridad`]: ok(prioridad),
      "GET /mapa/cdmx.geojson": ok(CONTORNO),
    }),
  );

  render(<PantallaMapa probarTeselas={sinTeselas} />);

  // El centro de mando ya no ofrece encender el simulacro de ciudad (lo pidió el equipo el 12 dic).
  expect(screen.queryByRole("switch", { name: "Simulacro de ciudad" })).toBeNull();
  const lista = await screen.findByRole("list", { name: "Orden de inspección" });
  await waitFor(() => expect(within(lista).getAllByRole("listitem")).toHaveLength(2));
  expect(within(lista).getAllByRole("listitem")[1].textContent).toContain("simulado");
  expect(within(lista).getAllByRole("listitem")[0].textContent).not.toContain("simulado");
  screen.getByRole("button", { name: /Edificio simulado 07.*simulado/ });
});

test("dos_edificios_en_el_mismo_punto_no_se_tapan", () => {
  const d = separarEncimados(
    [
      { id: "a", x: 100, y: 100 },
      { id: "b", x: 102, y: 101 },
      { id: "lejos", x: 400, y: 300 },
    ],
    44,
  );
  const [ax, ay] = d.get("a")!;
  const [bx, by] = d.get("b")!;
  expect(Math.hypot(100 + ax - (102 + bx), 100 + ay - (101 + by))).toBeGreaterThanOrEqual(40);
  expect(d.get("lejos")).toEqual([0, 0]);
});

// --- Vista 3D de la ciudad ---

const conTeselas = () => Promise.resolve(true);

/** Doble de MapLibre GL: guarda lo que la vista le pide y dispara `load` enseguida. */
function mapLibreDoble() {
  const visto = {
    opciones: null as Record<string, unknown> | null,
    capas: [] as { id: string }[],
    marcadores: [] as HTMLElement[],
    quitado: false,
  };
  class Map {
    private oyentes: Record<string, ((e?: unknown) => void)[]> = {};
    constructor(opciones: Record<string, unknown>) {
      visto.opciones = opciones;
      queueMicrotask(() => this.oyentes.load?.forEach((f) => f()));
    }
    on(evento: string, f: (e?: unknown) => void) {
      (this.oyentes[evento] ??= []).push(f);
    }
    off() {}
    addControl() {}
    addSource() {}
    getSource() {
      return undefined;
    }
    addLayer(capa: { id: string }) {
      visto.capas.push(capa);
    }
    project([lon, lat]: [number, number]) {
      return { x: lon * 1e5, y: lat * 1e5 };
    }
    fitBounds() {}
    jumpTo() {}
    remove() {
      visto.quitado = true;
    }
  }
  class Marker {
    private elemento: HTMLElement;
    constructor({ element }: { element: HTMLElement }) {
      this.elemento = element;
    }
    setLngLat() {
      return this;
    }
    setOffset() {
      return this;
    }
    addTo() {
      visto.marcadores.push(this.elemento);
      document.body.append(this.elemento);
      return this;
    }
    remove() {
      this.elemento.remove();
    }
  }
  class Control {}
  const gl = { Map, Marker, NavigationControl: Control, AttributionControl: Control } as unknown as MapLibre;
  return { gl, visto };
}

function fetchDelMapa(edificios: Edificio[]) {
  return crearFetchDoble({
    "GET /api/edificios": ok(edificios),
    "GET /api/eventos/abierto": ok(null),
    "GET /mapa/cdmx.geojson": ok(CONTORNO),
  });
}

test("con_internet_y_webgl_la_ciudad_se_dibuja_en_3d_con_los_marcadores_del_semaforo", async () => {
  vi.stubGlobal("fetch", fetchDelMapa([edificio("edi-a", "Torre A · maqueta", ESTADO_ROJO, { es_maqueta: true })]));
  const { gl, visto } = mapLibreDoble();

  render(<PantallaMapa probarTeselas={conTeselas} cargarMapa3d={() => Promise.resolve(gl)} />);

  const region = await screen.findByRole("region", { name: /Mapa 3D de la Ciudad de México/ });
  await waitFor(() => expect(region.getAttribute("aria-busy")).toBe("false"));
  // Cámara inclinada sobre la ciudad.
  expect(visto.opciones?.pitch).toBeGreaterThanOrEqual(45);
  // El contorno de las alcaldías se dibuja debajo de los edificios.
  await waitFor(() => expect(visto.capas.map((c) => c.id)).toContain("alcaldias"));

  const marcador = await screen.findByRole("button", { name: /Torre A · maqueta · Revisar primero/ });
  expect(marcador.getAttribute("data-estado")).toBe("rojo");
  act(() => marcador.click());
  expect(window.location.hash).toBe("#/edificio/edi-a");
  expect(screen.queryByRole("img", { name: /contorno local/i })).toBeNull();
});

test("si_la_vista_3d_no_carga_el_centro_de_mando_usa_el_mapa_plano", async () => {
  vi.stubGlobal("fetch", fetchDelMapa([edificio("edi-a", "Torre A · maqueta", ESTADO_ROJO, { es_maqueta: true })]));

  render(<PantallaMapa probarTeselas={conTeselas} cargarMapa3d={() => Promise.reject(new Error("sin red"))} />);

  await screen.findByRole("region", { name: /teselas de OpenStreetMap/ });
  expect(screen.queryByRole("region", { name: /Mapa 3D/ })).toBeNull();
  await screen.findByRole("button", { name: /Torre A · maqueta · Revisar primero/ });
});

test("sin_webgl_no_se_intenta_la_vista_3d", async () => {
  vi.stubGlobal("fetch", fetchDelMapa([]));
  expect(soportaWebGL()).toBe(false); // jsdom no tiene WebGL

  render(<PantallaMapa probarTeselas={conTeselas} />);

  await screen.findByRole("region", { name: /teselas de OpenStreetMap/ });
  expect(screen.queryByRole("region", { name: /Mapa 3D/ })).toBeNull();
  expect(document.querySelector("script[src*=maplibre]")).toBeNull();
});

test("los_edificios_reales_van_en_el_color_de_la_marca_nunca_en_colores_del_semaforo", () => {
  const paleta = { marca: "#3e108a", superficie: "#ffffff", fondo: "#f8f6fc", tinte: "#e4dbf5", linea: "#d6cbeb", texto: "#1d1033" }; // design-lint: ok
  const estilo = estiloCiudad(paleta);
  const capa = (id: string) => estilo.layers.find((c) => c.id === id) as { type: string; paint: Record<string, unknown> };

  expect(capa("muros").type).toBe("fill-extrusion");
  expect(JSON.stringify(capa("muros").paint["fill-extrusion-color"])).toContain(paleta.marca);
  expect(capa("techos").paint["fill-extrusion-color"]).toBe(paleta.superficie);
  // Los techos son una tapa sobre los muros: empiezan donde los muros terminan.
  expect(capa("techos").paint["fill-extrusion-base"]).toEqual(capa("muros").paint["fill-extrusion-height"]);
  expect(JSON.stringify(estilo)).not.toMatch(/estado|green|red|yellow/);
  expect(mezclar("#000000", "#ffffff", 0.5)).toBe("rgb(128, 128, 128)"); // design-lint: ok
});

test("los_edificios_locales_se_decodifican_con_su_altura_y_sin_dato_quedan_en_null", () => {
  const coleccion = decodificarEdificios({
    zona: [-99.18, 19.41, -99.118, 19.452],
    edificios: [
      [47.2, "ob", [[1000, 2000, 100, 0, 0, 100, -100, -100]]],
      [null, null, [[0, 0, 10, 0, 0, 10, -10, -10]]],
    ],
  });

  expect(coleccion.features).toHaveLength(2);
  expect(coleccion.features[0].properties.h).toBe(47.2);
  expect(coleccion.features[1].properties.h).toBeNull();
  const anillo = coleccion.features[0].geometry.coordinates[0];
  expect(anillo).toHaveLength(4);
  expect(anillo[0][0]).toBeCloseTo(-99.179, 6);
  expect(anillo[0][1]).toBeCloseTo(19.412, 6);
  expect(anillo[1][0]).toBeCloseTo(-99.1789, 6);
  // El anillo cierra: el último punto es el primero.
  expect(anillo[3][0]).toBeCloseTo(anillo[0][0], 9);
  expect(anillo[3][1]).toBeCloseTo(anillo[0][1], 9);
});

test("la_altura_de_los_muros_sale_del_dato_del_edificio_y_no_se_supone_cuando_falta", () => {
  const paleta = { marca: "#3e108a", superficie: "#ffffff", fondo: "#f8f6fc", tinte: "#e4dbf5", linea: "#d6cbeb", texto: "#1d1033" }; // design-lint: ok
  const estilo = estiloCiudad(paleta);
  const muros = estilo.layers.find((c) => c.id === "muros") as { source: string; minzoom: number; paint: Record<string, unknown> };

  expect(muros.source).toBe("edificios");
  expect(estilo.sources.edificios.type).toBe("geojson");
  // Altura en metros del dato `h`; sin dato, una losa baja de 3 m.
  expect(muros.paint["fill-extrusion-height"]).toEqual(["coalesce", ["get", "h"], 3]);
  // Con toda la ciudad en cuadro no se dibujan edificios (serían ruido de pixeles).
  expect(muros.minzoom).toBeGreaterThan(13);
});
