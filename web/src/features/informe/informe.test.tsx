import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  crearFetchDoble,
  EDIFICIO_DETALLE,
  error,
  EVENTO_ABIERTO,
  EVENTO_CERRADO,
  INFORME,
  MEDICION_DANADA,
  ok,
  StreamDoble,
} from "../../lib/datos/dobles";
import { reiniciarDatosParaPruebas, type Informe } from "../../lib/datos";
import PantallaInforme, { ruta } from "./index";

const EVT = EVENTO_ABIERTO.id;

function montar(rutas: Parameters<typeof crearFetchDoble>[0] = {}, id = "abierto") {
  const doble = crearFetchDoble({
    "GET /api/eventos": ok([EVENTO_ABIERTO]),
    [`GET /api/eventos/${EVT}/informe`]: ok(INFORME),
    [`GET /api/edificios/${EDIFICIO_DETALLE.id}`]: ok(EDIFICIO_DETALLE),
    ...rutas,
  });
  vi.stubGlobal("fetch", doble);
  return { doble, ...render(<PantallaInforme params={{ id }} />) };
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

test("el_informe_vive_en_su_ruta", () => {
  expect(ruta).toBe("/informe/:id");
});

test("el_aviso_de_tamizaje_aparece_antes_del_orden", async () => {
  montar();
  const orden = await screen.findByRole("list", { name: "Orden de inspección" });
  const aviso = screen.getByRole("note", { name: "Aviso de tamizaje del informe" });
  expect(aviso.textContent).toContain(INFORME.aviso_tamizaje);
  // El aviso va arriba del orden en el documento (y en la hoja impresa), no al pie.
  expect(aviso.compareDocumentPosition(orden) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  // El orden trae número, estado en texto, caída y frecuencias con su incertidumbre.
  const renglon = within(orden).getAllByRole("listitem")[0];
  expect(renglon.textContent).toContain("Torre de prueba · maqueta");
  expect(renglon.textContent).toContain("Revisar primero");
  expect(renglon.textContent).toContain("19.0 %");
  expect(renglon.textContent).toContain("4.20 ± 0.05 Hz");
  expect(renglon.textContent).toContain("3.40 ± 0.05 Hz");
  expect(screen.getByText(INFORME.texto)).toBeTruthy();
});

test("declara_si_la_redaccion_es_por_plantilla", async () => {
  montar();
  expect(await screen.findByText("Redacción por plantilla")).toBeTruthy();
  expect(screen.getAllByText(/umbrales de demostración, sin calibrar/i).length).toBeGreaterThan(0);
  expect(screen.getByText(/estructura a escala/)).toBeTruthy();
  // La medición del evento era sintética: el renglón lo dice.
  expect(await screen.findByText(/medición sintética/)).toBeTruthy();
  cleanup();
  reiniciarDatosParaPruebas();

  const conClaude: Informe = { ...INFORME, redaccion: "claude" };
  montar({ [`GET /api/eventos/${EVT}/informe`]: ok(conClaude) });
  expect(await screen.findByText("Redacción de Claude")).toBeTruthy();
  expect(screen.queryByText("Redacción por plantilla")).toBeNull();
});

test("una_medicion_grabada_dice_que_es_grabada", async () => {
  const grabada = { ...MEDICION_DANADA, origen: "archivo" as const, demo_data: false };
  montar({
    [`GET /api/edificios/${EDIFICIO_DETALLE.id}`]: ok({
      ...EDIFICIO_DETALLE,
      mediciones: [EDIFICIO_DETALLE.mediciones[0], grabada],
    }),
  });
  expect(await screen.findByText(/medición grabada el/)).toBeTruthy();
});

test("sin_evento_muestra_el_estado_vacio", async () => {
  const { doble } = montar({ "GET /api/eventos": ok([]) });
  expect(await screen.findByText(/Todavía no hay un sismo registrado/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Generar informe" })).toBeNull();
  expect(doble.llamadas.some((l) => l.includes("/informe"))).toBe(false);
});

test("sin_informe_genera_uno_con_el_boton", async () => {
  let generado = false;
  const { doble } = montar({
    [`GET /api/eventos/${EVT}/informe`]: () => (generado ? ok(INFORME) : error(404, "Todavía no hay un informe.")),
    [`POST /api/eventos/${EVT}/informe`]: () => {
      generado = true;
      return { status: 201, cuerpo: INFORME };
    },
  });
  const boton = await screen.findByRole("button", { name: "Generar informe" });
  expect(screen.getByText(/Todavía no se ha generado el informe/)).toBeTruthy();
  await act(async () => {
    fireEvent.click(boton);
  });
  await screen.findByRole("list", { name: "Orden de inspección" });
  expect(doble.llamadas).toContain(`POST /api/eventos/${EVT}/informe`);
});

test("usa_el_ultimo_evento_cerrado_si_no_hay_uno_abierto", async () => {
  const otro = { ...EVENTO_CERRADO, id: "evt-viejo", nombre: "Sismo anterior" };
  const { doble } = montar({ "GET /api/eventos": ok([EVENTO_CERRADO, otro]) });
  await screen.findByRole("list", { name: "Orden de inspección" });
  expect(doble.llamadas).toContain(`GET /api/eventos/${EVT}/informe`);
  expect(screen.getAllByText(/Sismo de prueba/).length).toBeGreaterThan(0);
});

test("evento_sin_mediciones_y_error", async () => {
  const sinMediciones: Informe = {
    ...INFORME,
    demo_data: false,
    orden: [],
    texto: "Todavía no hay mediciones aceptadas posteriores a «Sismo de prueba». No hay orden de inspección que proponer: falta tomar el pulso de los edificios.",
  };
  montar({ [`GET /api/eventos/${EVT}/informe`]: ok(sinMediciones) });
  expect(await screen.findByText(sinMediciones.texto)).toBeTruthy();
  expect(screen.getByText(/Ningún edificio en la lista/)).toBeTruthy();
  cleanup();
  reiniciarDatosParaPruebas();

  montar({ "GET /api/eventos": { falloDeRed: true } });
  await waitFor(() => expect(screen.getByRole("button", { name: "Reintentar" })).toBeTruthy());
});
