import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  crearFetchDoble,
  EDIFICIO_DETALLE,
  error,
  MEDICION_DANADA,
  MEDICION_RECHAZADA,
  MEDICION_SANA,
  ok,
  REFERENCIA_COMPARADA,
  StreamDoble,
} from "../../lib/datos/dobles";
import { reiniciarDatosParaPruebas } from "../../lib/datos";
import Ficha, { ruta } from "./index";

const ID = EDIFICIO_DETALLE.id;

function montar(rutas: Parameters<typeof crearFetchDoble>[0] = {}) {
  const doble = crearFetchDoble({
    [`GET /api/edificios/${ID}`]: ok(EDIFICIO_DETALLE),
    [`GET /api/edificios/${ID}/referencias`]: ok([]),
    ...rutas,
  });
  vi.stubGlobal("fetch", doble);
  return { doble, ...render(<Ficha params={{ id: ID }} />) };
}

beforeEach(() => {
  StreamDoble.reiniciar();
  vi.stubGlobal("EventSource", StreamDoble);
  // jsdom no trae ResizeObserver; la gráfica solo lo usa para medir su caja.
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
});

afterEach(() => {
  cleanup();
  reiniciarDatosParaPruebas();
  vi.unstubAllGlobals();
});

test("la_ficha_vive_en_la_ruta_del_edificio", () => {
  expect(ruta).toBe("/edificio/:id");
});

test("muestra_frecuencia_con_incertidumbre", async () => {
  montar();
  expect((await screen.findAllByText("4.20 ± 0.05")).length).toBeGreaterThan(0);
  expect(screen.getAllByText("3.40 ± 0.05").length).toBeGreaterThan(0);
  // La caída sale del estado calculado por el servidor, con su leyenda de umbrales.
  expect(screen.getByText("19.0")).toBeTruthy();
  expect(screen.getAllByText(/umbrales de demostración, sin calibrar/).length).toBeGreaterThan(0);
  expect(screen.getAllByText("Revisar primero").length).toBeGreaterThan(0);
  // El héroe rotula los dos picos en Hz.
  expect(screen.getByText("4.20 Hz antes")).toBeTruthy();
  expect(screen.getByText("3.40 Hz después")).toBeTruthy();
});

test("medicion_rechazada_se_muestra_con_su_motivo", async () => {
  montar();
  const historial = await screen.findByLabelText("Historial de mediciones");
  expect(within(historial).getByText(/Solo se detectaron 2 golpes válidos/)).toBeTruthy();
  expect(within(historial).getByText(/Rechazada/)).toBeTruthy();
  // Las tres mediciones están, la rechazada no se esconde.
  expect(within(historial).getAllByRole("listitem")).toHaveLength(3);
  expect(within(historial).getByText(/Línea base/)).toBeTruthy();
});

test("sin_referencia_la_validacion_dice_no_medido", async () => {
  montar();
  const validacion = await screen.findByLabelText("Validación");
  await waitFor(() => expect(within(validacion).getByText(/no medido/)).toBeTruthy());
});

test("con_referencia_la_validacion_muestra_la_diferencia", async () => {
  montar({ [`GET /api/edificios/${ID}/referencias`]: ok([REFERENCIA_COMPARADA]) });
  const validacion = await screen.findByLabelText("Validación");
  await waitFor(() => expect(within(validacion).getByText(/0\.02 Hz/)).toBeTruthy());
  expect(within(validacion).getByText(/0\.5 %/)).toBeTruthy();
  expect(within(validacion).queryByText(/no medido/)).toBeNull();
});

test("una_medicion_grabada_dice_que_es_grabada", async () => {
  const grabada = { ...MEDICION_DANADA, origen: "archivo", demo_data: false, tomada_en: "2026-12-12T08:12:00Z" };
  montar({
    [`GET /api/edificios/${ID}`]: ok({ ...EDIFICIO_DETALLE, mediciones: [MEDICION_SANA, MEDICION_RECHAZADA, grabada] }),
  });
  const historial = await screen.findByLabelText("Historial de mediciones");
  expect(within(historial).getByText(/medición grabada el/)).toBeTruthy();
  expect(within(historial).getAllByText(/sintética/).length).toBe(2);
});

test("se_actualiza_sola_al_llegar_una_medicion_del_edificio", async () => {
  montar();
  await screen.findByLabelText("Historial de mediciones");
  const nueva = { ...MEDICION_DANADA, id: "med-nueva", f0_hz: 3.1, tomada_en: "2026-12-12T09:00:00Z" };
  act(() => StreamDoble.actual.emitir("medicion", nueva));
  await waitFor(() => expect(screen.getAllByText("3.10 ± 0.05").length).toBeGreaterThan(0));
});

test("estados_cargando_y_error", async () => {
  montar({ [`GET /api/edificios/${ID}`]: error(404, "No existe el edificio edi-prueba-a.") });
  expect(screen.getByText(/Cargando/)).toBeTruthy();
  expect(await screen.findByText("No existe el edificio edi-prueba-a.")).toBeTruthy();
});

test("la_comparacion_usa_la_medicion_que_uso_el_semaforo", async () => {
  // Plan B: la medición grabada se tomó antes que la línea base, pero es la que el semáforo comparó.
  const grabada = { ...MEDICION_DANADA, origen: "archivo", demo_data: false, tomada_en: "2026-12-11T18:00:00Z" };
  montar({
    [`GET /api/edificios/${ID}`]: ok({
      ...EDIFICIO_DETALLE,
      estado: { ...EDIFICIO_DETALLE.estado, calculado_con: { linea_base_id: MEDICION_SANA.id, medicion_id: grabada.id } },
      mediciones: [grabada, MEDICION_SANA],
    }),
  });
  expect(await screen.findByText("3.40 Hz después")).toBeTruthy();
  expect(screen.getByText("4.20 Hz antes")).toBeTruthy();
});

test("pendiente_tras_el_sismo_no_muestra_una_medicion_actual", async () => {
  montar({
    [`GET /api/edificios/${ID}`]: ok({
      ...EDIFICIO_DETALLE,
      estado: {
        ...EDIFICIO_DETALLE.estado,
        color: "gris",
        texto: "Pendiente de medir tras el sismo",
        caida_pct: null,
        u_pct: null,
        prioridad: null,
        calculado_con: { linea_base_id: MEDICION_SANA.id, medicion_id: null },
      },
      mediciones: [MEDICION_SANA, MEDICION_DANADA],
    }),
  });
  expect(await screen.findByText(/Falta una medición aceptada/)).toBeTruthy();
  expect(screen.getByText("sin medición aceptada")).toBeTruthy();
});

test("al_llegar_el_estado_la_comparacion_pasa_a_la_medicion_nueva", async () => {
  montar();
  await screen.findByText("3.40 Hz después");
  const nueva = { ...MEDICION_DANADA, id: "med-nueva", f0_hz: 3.1, tomada_en: "2026-12-12T09:00:00Z" };
  act(() => StreamDoble.actual.emitir("medicion", nueva));
  // El historial ya la muestra; la comparación espera al estado que el servidor calcula con ella.
  await waitFor(() => expect(screen.getAllByText("3.10 ± 0.05").length).toBe(1));
  expect(screen.getByText("3.40 Hz después")).toBeTruthy();
  act(() =>
    StreamDoble.actual.emitir("estado", {
      ...EDIFICIO_DETALLE.estado,
      caida_pct: 26.2,
      calculado_con: { linea_base_id: MEDICION_SANA.id, medicion_id: "med-nueva" },
    }),
  );
  await waitFor(() => expect(screen.getByText("3.10 Hz después")).toBeTruthy());
  expect(screen.getByText("26.2")).toBeTruthy();
});
