import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  crearFetchDoble,
  EDIFICIO_SIN_LINEA_BASE,
  error,
  EVENTO_ABIERTO,
  MEDICION_DANADA,
  MEDICION_RECHAZADA,
  NODO_ESTADO,
  NODO_PROGRESO,
  ok,
  StreamDoble,
  ZONAS,
  type FetchDoble,
  type RespuestaDoble,
} from "../../lib/datos/dobles";
import { reiniciarDatosParaPruebas, type NodoEstado } from "../../lib/datos";
import Medicion from "./index";

beforeEach(() => {
  StreamDoble.reiniciar();
  vi.stubGlobal("EventSource", StreamDoble);
});

afterEach(() => {
  cleanup();
  reiniciarDatosParaPruebas();
  vi.unstubAllGlobals();
});

function conServidor(nodo: RespuestaDoble): FetchDoble {
  const doble = crearFetchDoble({
    "GET /api/nodo/estado": nodo,
    "GET /api/edificios": ok([EDIFICIO_SIN_LINEA_BASE]),
    "GET /api/eventos/abierto": ok(null),
  });
  vi.stubGlobal("fetch", doble);
  return doble;
}

const MIDIENDO: NodoEstado = { ...NODO_ESTADO, midiendo: true, edificio_id: EDIFICIO_SIN_LINEA_BASE.id };

test("no_deja_medir_con_menos_de_tres_referencias", async () => {
  const doble = conServidor(ok({ ...NODO_ESTADO, zonas: { ...ZONAS, referencias: ZONAS.referencias.slice(0, 2) } }));
  render(<Medicion params={{}} />);

  expect(await screen.findByText(/falta 1 referencia/i)).toBeTruthy();
  const continuar = screen.getByRole("button", { name: /continuar a medir/i }) as HTMLButtonElement;
  expect(continuar.disabled).toBe(true);
  fireEvent.click(continuar);
  const tomar = screen.queryByRole("button", { name: /tomar pulso/i }) as HTMLButtonElement | null;
  expect(tomar === null || tomar.disabled).toBe(true);
  expect(doble.llamadas).not.toContain("POST /api/nodo/medir");
});

test("medicion_rechazada_muestra_motivo_y_no_ofrece_linea_base", async () => {
  conServidor(ok(MIDIENDO));
  render(<Medicion params={{}} />);
  await screen.findByText(/midiendo/i);

  act(() => StreamDoble.actual.emitir("medicion", MEDICION_RECHAZADA));

  expect(await screen.findByText(MEDICION_RECHAZADA.motivo_rechazo as string)).toBeTruthy();
  expect(screen.getByText(/cómo corregirla/i)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /línea base/i })).toBeNull();
  expect(screen.getByRole("button", { name: /ver en el mapa/i })).toBeTruthy();
});

test("el_progreso_del_nodo_dibuja_la_vibracion", async () => {
  conServidor(ok(MIDIENDO));
  render(<Medicion params={{}} />);
  await screen.findByText(/midiendo/i);

  act(() => StreamDoble.actual.emitir("nodo_progreso", NODO_PROGRESO));
  act(() =>
    StreamDoble.actual.emitir("nodo_progreso", {
      ...NODO_PROGRESO,
      t_s: 3.4,
      por_piso_px: [0.2, -0.1, 0.9],
      golpes_detectados: 2,
      restante_s: 16.6,
    }),
  );

  const grafica = await screen.findByRole("img", { name: /vibración en vivo/i });
  const lineas = grafica.querySelectorAll("polyline");
  expect(lineas).toHaveLength(3);
  for (const linea of lineas) expect(linea.getAttribute("points")?.split(" ")).toHaveLength(2);
  expect(screen.getByText(/2 golpes detectados/i)).toBeTruthy();
  expect(screen.getByText(/17 s/)).toBeTruthy();
});

test("sin_nodo_local_explica_que_falta", async () => {
  conServidor(error(404, "El nodo local está apagado (NODO_LOCAL=off)."));
  render(<Medicion params={{}} />);

  expect(await screen.findByText(/nodo local está apagado/i)).toBeTruthy();
  expect(screen.getByText(/NODO_LOCAL=on/)).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("img", { name: /espectro/i })).toBeNull());
  expect(screen.queryByRole("img", { name: /vibración/i })).toBeNull();
});

test("con_sismo_abierto_guardar_linea_base_no_es_primario_y_pide_confirmar", async () => {
  const doble = conServidor(ok(MIDIENDO));
  doble.responder("GET /api/eventos/abierto", ok(EVENTO_ABIERTO));
  const ruta = `POST /api/edificios/${EDIFICIO_SIN_LINEA_BASE.id}/linea-base`;
  doble.responder(ruta, ok(EDIFICIO_SIN_LINEA_BASE));
  render(<Medicion params={{}} />);
  await screen.findByText(/midiendo/i);

  const tras = { ...MEDICION_DANADA, edificio_id: EDIFICIO_SIN_LINEA_BASE.id, evento_id: EVENTO_ABIERTO.id };
  act(() => StreamDoble.actual.emitir("medicion", tras));

  const guardar = await screen.findByRole("button", { name: /línea base/i });
  expect(guardar.className).not.toContain("boton-primario");
  const primarios = document.querySelectorAll(".boton-primario");
  expect(primarios).toHaveLength(1);
  expect(primarios[0].textContent).toMatch(/ver en el mapa/i);

  // Un clic por error no reemplaza la línea base: pide confirmar.
  fireEvent.click(guardar);
  expect(doble.llamadas).not.toContain(ruta);
  expect(screen.getByText(/se pierde la comparación/i)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /sí, reemplazar/i }));
  await waitFor(() => expect(doble.llamadas).toContain(ruta));
});
