import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AppShell } from "../../lib/ui";
import { TEXTO_TAMIZAJE } from "../../lib/ui/AvisoTamizaje";
import { dentro, proyectar, SIMULADOS, TORRE_A } from "./contorno";
import Landing, { ruta } from "./index";
// El archivo real de la ciudad, leído como texto: las pruebas no usan red.
import textoGeojson from "../../../public/mapa/cdmx.geojson?raw";

const GEOJSON = JSON.parse(textoGeojson);
const palabras = (e: Element) => (e.textContent ?? "").replace(/\s+/g, " ").trim();

function montar({ webgl = false, menosMovimiento = false, contorno = true } = {}) {
  const pedidos: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    pedidos.push(String(url));
    return Promise.resolve(contorno ? { ok: true, json: () => Promise.resolve(GEOJSON) } : { ok: false, json: () => Promise.resolve(null) });
  });
  vi.stubGlobal("matchMedia", (q: string) => ({
    matches: menosMovimiento && q.includes("reduce"),
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
  if (webgl) {
    vi.stubGlobal("WebGLRenderingContext", function WebGLRenderingContext() {});
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({} as unknown as RenderingContext);
  }
  return { pedidos, ...render(<Landing />) };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("sin WebGL el landing se dibuja completo y apilado, con el dibujo vectorial", async () => {
  const { container } = montar();
  expect(ruta).toBe("/");
  expect(container.querySelector(".landing")).not.toBeNull();
  expect(container.querySelector(".landing-viaje")).toBeNull();
  expect(container.querySelector("canvas")).toBeNull();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Después del sismo,qué edificiorevisar primero");
  // el dibujo de respaldo: la torre, el contorno de la ciudad y el punto de la maqueta con su estado en texto
  const respaldo = container.querySelector("figure.landing-respaldo")!;
  expect(respaldo.querySelector("svg.torre")).not.toBeNull();
  await waitFor(() => expect(screen.getByTestId("mapa-cdmx")).toBeTruthy());
  expect(palabras(respaldo)).toContain("Torre A · maqueta");
  expect(palabras(respaldo)).toContain("Revisar primero");
  expect(palabras(respaldo)).toContain("Ilustración del método, no una medición");
  // las diez secciones del recorrido siguen ahí
  expect(container.querySelectorAll(".landing-est")).toHaveLength(10);
});

test("el aviso de tamizaje está completo en el primer pantallazo y en el pie", () => {
  vi.stubGlobal("fetch", () => Promise.resolve({ ok: false, json: () => Promise.resolve(null) }));
  const { container } = render(
    <AppShell nav={null}>
      <Landing />
    </AppShell>,
  );
  // el armazón lo pone arriba de todo y el landing no lo quita ni lo tapa
  const aviso = screen.getByRole("note", { name: "Aviso de tamizaje" });
  expect(palabras(aviso)).toBe(TEXTO_TAMIZAJE);
  const heroe = container.querySelector(".landing-heroe")!;
  expect(aviso.compareDocumentPosition(heroe) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(palabras(container.querySelector("footer.landing-pie")!)).toContain(TEXTO_TAMIZAJE);
  // ningún texto promete seguridad ni diagnóstico
  const todo = palabras(container.querySelector(".landing")!).toLowerCase();
  expect(todo).not.toMatch(/diagn[oó]stic|detecta da[nñ]o|es seguro|gobierno de la ciudad/);
});

test("las dos acciones del héroe llevan al centro de mando y a Tomar pulso", () => {
  const { container } = montar();
  const heroe = within(container.querySelector<HTMLElement>(".landing-heroe")!);
  const enlaces = heroe.getAllByRole("link");
  expect(enlaces.map((a) => [a.textContent, a.getAttribute("href")])).toEqual([
    ["Abrir el centro de mando", "#/mapa"],
    ["Tomar pulso", "#/medicion"],
  ]);
});

test("con movimiento reducido queda la versión apilada aunque haya WebGL", async () => {
  const { container } = montar({ webgl: true, menosMovimiento: true });
  expect(container.querySelector(".landing-viaje")).toBeNull();
  expect(container.querySelector("canvas")).toBeNull();
  expect(container.querySelector("figure.landing-respaldo svg.torre")).not.toBeNull();
  await waitFor(() => expect(screen.getByTestId("mapa-cdmx")).toBeTruthy());
});

test("con WebGL y sin esa preferencia se arma el viaje, y si la escena no carga vuelve a la versión apilada", async () => {
  const { container } = montar({ webgl: true });
  expect(container.querySelector(".landing-viaje canvas")).not.toBeNull();
  expect(palabras(container.querySelector(".landing-pie-escena")!)).toContain("Ilustración del método, no una medición");
  // en las pruebas three.js no existe: la carga falla y la página no se queda con un lienzo vacío
  await waitFor(() => expect(container.querySelector(".landing-viaje")).toBeNull());
  expect(container.querySelector("figure.landing-respaldo svg.torre")).not.toBeNull();
});

test("el semáforo lleva sus textos exactos, su regla y los umbrales rotulados", () => {
  const { container } = montar();
  const semaforo = palabras(container.querySelector(".landing-semaforo")!);
  for (const t of ["Sin línea base", "Pendiente de medir tras el sismo", "Medición no concluyente", "Sin cambio medible", "Revisar pronto", "Revisar primero"])
    expect(semaforo).toContain(t);
  expect(semaforo).toContain("Amarillo. La caída es de 5 % o más y supera su incertidumbre.");
  expect(semaforo).toContain("Rojo. La caída, menos su incertidumbre, pasa de 15 %.");
  expect(semaforo).toContain("umbrales de demostración, sin calibrar");
  // los puntos extra son simulados y lo dicen
  const orden = palabras(container.querySelector(".landing-orden")!);
  for (const s of SIMULADOS) expect(orden).toContain(s.nombre);
  expect(SIMULADOS.every((s) => /^Edificio simulado \d\d$/.test(s.nombre))).toBe(true);
});

test("el contorno sale del archivo de la ciudad: 16 alcaldías y los puntos caen dentro", () => {
  const c = proyectar(GEOJSON)!;
  expect(c.alcaldias).toHaveLength(16);
  expect(c.ancho).toBe(200);
  expect(c.alto).toBeGreaterThan(c.ancho); // la ciudad es más alta que ancha
  expect(c.ciudad.length).toBeGreaterThan(60);
  for (const a of c.alcaldias) expect(a.length).toBeGreaterThanOrEqual(8);
  for (const [x, y] of [TORRE_A, ...SIMULADOS.map((s) => s.en)]) {
    expect(dentro(c.ciudad, x, y)).toBe(true);
    expect(c.alcaldias.filter((a) => dentro(a, x, y))).toHaveLength(1);
  }
  expect(proyectar({ features: [] })).toBeNull();
  expect(proyectar(null)).toBeNull();
});

test("sin el archivo del contorno el landing sigue en pie, sin mapa", async () => {
  const { container, pedidos } = montar({ contorno: false });
  await waitFor(() => expect(pedidos).toContain("/mapa/cdmx.geojson"));
  expect(screen.queryByTestId("mapa-cdmx")).toBeNull();
  expect(palabras(container.querySelector("figure.landing-respaldo")!)).toContain("Torre A · maqueta");
});
