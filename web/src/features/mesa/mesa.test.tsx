import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { crearFetchDoble, error, ok } from "../../lib/datos/dobles";
import type { MesaEstado } from "./cliente";
import { PanelMesa } from "./PanelMesa";

const QUIETA: MesaEstado = {
  disponible: true, motivo: null, arduino_conectado: true, temblando: false,
  intensidad: null, segundos: null, transcurrido_s: null, fuerza_pct: null, motor_pct: null,
  escenario: null, fase: null, fases: null,
};
const TEMBLANDO: MesaEstado = { ...QUIETA, temblando: true, intensidad: 7, segundos: 12, transcurrido_s: 3.5, fuerza_pct: 80, motor_pct: 70 };
const SIN_MESA: MesaEstado = { ...QUIETA, disponible: false, arduino_conectado: false, motivo: "La mesa no está configurada: falta MESA_URL en .env." };

function montar(rutas: Parameters<typeof crearFetchDoble>[0]) {
  const doble = crearFetchDoble(rutas);
  const cuerpos: Record<string, unknown> = {};
  const espia = vi.fn(async (entrada: RequestInfo | URL, init?: RequestInit) => {
    if (init?.body) cuerpos[String(entrada)] = JSON.parse(String(init.body));
    return doble(entrada, init);
  });
  vi.stubGlobal("fetch", espia);
  render(<PanelMesa intervaloMs={20} />);
  return { doble, cuerpos, panel: () => screen.getByRole("region", { name: "Mesa sísmica" }) };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("sin_mesa_el_panel_dice_no_disponible", async () => {
  const { panel } = montar({ "GET /api/mesa/estado": ok(SIN_MESA) });
  await within(panel()).findByText("Mesa no disponible");
  expect(within(panel()).getByText(SIN_MESA.motivo!)).toBeTruthy();
  // Sin mesa no hay controles muertos: ni deslizadores ni botones de sismo.
  expect(within(panel()).queryAllByRole("slider")).toHaveLength(0);
  expect(within(panel()).queryByRole("button", { name: "Iniciar sismo" })).toBeNull();
  expect(within(panel()).queryByRole("button", { name: "Parar" })).toBeNull();
});

test("si_el_servidor_no_responde_el_panel_lo_dice", async () => {
  const { panel } = montar({ "GET /api/mesa/estado": { falloDeRed: true } });
  await within(panel()).findByText("Mesa no disponible");
  expect(within(panel()).getByText(/El servidor no responde/)).toBeTruthy();
  expect(within(panel()).queryByRole("button", { name: "Iniciar sismo" })).toBeNull();
});

test("con_el_arduino_desconectado_no_hay_controles", async () => {
  const { panel } = montar({ "GET /api/mesa/estado": ok({ ...QUIETA, arduino_conectado: false }) });
  await within(panel()).findByText(/Arduino no está conectado/);
  expect(within(panel()).queryByRole("button", { name: "Iniciar sismo" })).toBeNull();
});

test("iniciar_manda_intensidad_y_duracion", async () => {
  const { panel, cuerpos, doble } = montar({ "GET /api/mesa/estado": ok(QUIETA), "POST /api/mesa/sismo": ok({ ok: true }) });
  const nivel = await within(panel()).findByRole("slider", { name: "Nivel de la mesa, de 1 a 10" });
  fireEvent.change(nivel, { target: { value: "8" } });
  fireEvent.change(within(panel()).getByRole("slider", { name: "Duración en segundos" }), { target: { value: "15" } });
  fireEvent.click(within(panel()).getByRole("button", { name: "Iniciar sismo" }));
  await waitFor(() => expect(doble.llamadas).toContain("POST /api/mesa/sismo"));
  expect(cuerpos["/api/mesa/sismo"]).toEqual({ intensidad: 8, segundos: 15 });
});

test("una_orden_rechazada_muestra_el_motivo_del_servidor", async () => {
  const { panel } = montar({
    "GET /api/mesa/estado": ok(QUIETA),
    "POST /api/mesa/sismo": error(503, "La mesa rechazó la clave: revise MESA_TOKEN en .env."),
  });
  fireEvent.click(await within(panel()).findByRole("button", { name: "Iniciar sismo" }));
  const alerta = await within(panel()).findByRole("alert");
  expect(alerta.textContent).toContain("La mesa rechazó la clave");
});

test("parar_esta_a_la_vista_mientras_tiembla", async () => {
  const { panel, doble } = montar({ "GET /api/mesa/estado": ok(TEMBLANDO), "POST /api/mesa/parar": ok({ ok: true }) });
  const parar = await within(panel()).findByRole("button", { name: "Parar" });
  expect(within(panel()).getByText("Temblando")).toBeTruthy();
  expect(within(panel()).getByText(/Nivel 7 de 10/)).toBeTruthy();
  expect(within(panel()).getByText(/3\.5 de 12 s/)).toBeTruthy();
  // Mientras tiembla no se ofrece otro sismo: la única acción es parar.
  expect(within(panel()).queryByRole("button", { name: "Iniciar sismo" })).toBeNull();
  fireEvent.click(parar);
  await waitFor(() => expect(doble.llamadas).toContain("POST /api/mesa/parar"));
});

test("el_nivel_no_se_llama_richter", async () => {
  const { panel } = montar({ "GET /api/mesa/estado": ok(QUIETA) });
  await within(panel()).findByRole("slider", { name: "Nivel de la mesa, de 1 a 10" });
  const nombres = within(panel()).getAllByRole("slider").map((d) => d.getAttribute("aria-label") ?? "");
  expect(nombres.join(" ")).not.toMatch(/richter|magnitud|intensidad/i);
  expect(within(panel()).getByText(/No es magnitud ni escala de Richter/)).toBeTruthy();
});
