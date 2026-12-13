import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { crearFetchDoble, error, MEDICION_DANADA, MEDICION_SANA, ok, type FetchDoble } from "../../../lib/datos/dobles";
import { reiniciarDatosParaPruebas } from "../../../lib/datos";
import type { Formas, Historial, MedicionConCamara } from "./datos";
import { Pulso } from "./Pulso";

afterEach(() => {
  cleanup();
  reiniciarDatosParaPruebas();
  vi.unstubAllGlobals();
});

const EDIFICIO = "edi-torre-a";

// La serie de docs/historial.md: dos aceptadas, una rechazada dentro de un simulacro de sismo y una aceptada después.
function entrada(
  medicion_id: string,
  tomada_en: string,
  f0_hz: number | null,
  extra: Partial<Historial["serie"][number]> = {},
): Historial["serie"][number] {
  return {
    medicion_id,
    tomada_en,
    origen: "sintetico",
    demo_data: true,
    f0_hz,
    incertidumbre_hz: f0_hz === null ? null : 0.05,
    aceptada: f0_hz !== null,
    motivo_rechazo: null,
    evento_id: null,
    caida_desde_inicio_pct: null,
    u_desde_inicio_pct: null,
    caida_desde_anterior_pct: null,
    u_desde_anterior_pct: null,
    estado: {
      color: "verde",
      caida_pct: 0.0,
      u_pct: 1.7,
      texto: "Sin cambio medible",
      nota: null,
      calculado_con: { linea_base_id: "med-base", medicion_id },
    },
    ...extra,
  };
}

const HISTORIAL: Historial = {
  edificio_id: EDIFICIO,
  desde: null,
  hasta: null,
  linea_base_id: "med-base",
  demo_data: true,
  serie: [
    entrada("med-base", "2026-12-12T08:00:00Z", 4.2, { caida_desde_inicio_pct: 0.0 }),
    entrada("med-dos", "2026-12-12T09:00:00Z", 4.1, {
      caida_desde_inicio_pct: 2.4,
      u_desde_inicio_pct: 1.7,
      caida_desde_anterior_pct: 2.4,
      u_desde_anterior_pct: 1.7,
      estado: {
        color: "verde",
        caida_pct: 2.4,
        u_pct: 1.7,
        texto: "Sin cambio medible",
        nota: null,
        calculado_con: { linea_base_id: "med-base", medicion_id: "med-dos" },
      },
    }),
    entrada("med-anulada", "2026-12-12T10:40:00Z", null, {
      motivo_rechazo: "La cámara se movió durante la medición.",
      evento_id: "evt-uno",
      estado: {
        color: "gris",
        caida_pct: null,
        u_pct: null,
        texto: "Pendiente de medir tras el sismo",
        nota: null,
        calculado_con: { linea_base_id: "med-base", medicion_id: null },
      },
    }),
    entrada("med-tras", "2026-12-12T11:00:00Z", 3.4, {
      evento_id: "evt-uno",
      caida_desde_inicio_pct: 19.0,
      u_desde_inicio_pct: 1.7,
      caida_desde_anterior_pct: 17.1,
      u_desde_anterior_pct: 1.7,
      estado: {
        color: "rojo",
        caida_pct: 19.0,
        u_pct: 1.7,
        texto: "Revisar primero",
        nota: null,
        calculado_con: { linea_base_id: "med-base", medicion_id: "med-tras" },
      },
    }),
  ],
  eventos: [{ id: "evt-uno", nombre: "Simulacro de sismo", iniciado_en: "2026-12-12T10:30:00Z", cerrado_en: null }],
  resumen: {
    primera: { medicion_id: "med-base", tomada_en: "2026-12-12T08:00:00Z", f0_hz: 4.2, incertidumbre_hz: 0.05 },
    ultima: { medicion_id: "med-tras", tomada_en: "2026-12-12T11:00:00Z", f0_hz: 3.4, incertidumbre_hz: 0.05 },
    caida_total_pct: 19.0,
    u_caida_total_pct: 1.7,
    caida_total_hz: 0.8,
    incertidumbre_caida_total_hz: 0.071,
    aceptadas: 3,
    rechazadas: 1,
    eventos_en_medio: 1,
    nota: null,
  },
};

const ANULADA: MedicionConCamara = {
  ...MEDICION_DANADA,
  id: "med-anulada",
  edificio_id: EDIFICIO,
  tomada_en: "2026-12-12T10:40:00Z",
  aceptada: false,
  f0_hz: null,
  incertidumbre_hz: null,
  calidad: null,
  motivo_rechazo: "La cámara se movió durante la medición.",
  f0_cruda_hz: 4.21,
  por_piso: [],
  evento_id: "evt-uno",
  camara: {
    movimiento_px: 0.9885,
    rotacion_grados: 0.417,
    residuo_px: 0.0288,
    f_camara_hz: 4.0,
    decision: "anulada",
    explicacion:
      "No se pudo separar el movimiento de la cámara del de la torre: la cámara vibró a 4.0 Hz, dentro de la banda de la torre, con 4.7 veces su amplitud. Medición anulada.",
  },
};

const MEDICIONES: MedicionConCamara[] = [
  { ...MEDICION_SANA, id: "med-base", edificio_id: EDIFICIO, f0_hz: 4.2, camara: null },
  { ...MEDICION_SANA, id: "med-dos", edificio_id: EDIFICIO, tomada_en: "2026-12-12T09:00:00Z", f0_hz: 4.1, camara: null },
  ANULADA,
  { ...MEDICION_DANADA, id: "med-tras", edificio_id: EDIFICIO, tomada_en: "2026-12-12T11:00:00Z", f0_hz: 3.4, evento_id: "evt-uno", camara: null },
];

// Dos zonas del ejemplo de docs/formas.md, con sus primeros puntos de trayectoria.
const FORMAS: Formas = {
  medicion_id: "med-tras",
  edificio_id: EDIFICIO,
  demo_data: true,
  guardada_en: "2026-12-12T11:00:21.512Z",
  modelo: "opencv-grabcut",
  foto: { ancho_px: 320, alto_px: 240, tomada_en: "2026-12-12T11:00:00Z", disponible: false, url: null },
  contornos: [
    {
      zona_id: "piso-1",
      tipo: "piso",
      piso: 1,
      puntos_px: [[123.0, 146.0], [122.0, 188.0], [197.0, 188.0], [195.0, 146.0]],
      area_px2: 3089.5,
      centroide: { x_px: 159.28, y_px: 167.07 },
      caja: { x: 122, y: 146, ancho: 75, alto: 42 },
      metodo: "grabcut",
    },
    {
      zona_id: "referencia-1",
      tipo: "referencia",
      piso: null,
      puntos_px: [[16.0, 168.0], [16.0, 205.0], [66.0, 205.0], [66.0, 168.0]],
      area_px2: 1850.0,
      centroide: { x_px: 41.0, y_px: 186.5 },
      caja: { x: 16, y: 168, ancho: 50, alto: 37 },
      metodo: "grabcut",
    },
  ],
  trayectorias: [
    {
      zona_id: "piso-1",
      perdida: false,
      t_s: [0.0, 0.1, 0.204, 0.331],
      x_px: [159.28, 162.057, 163.132, 161.058],
      y_px: [167.07, 167.412, 166.704, 165.084],
    },
    {
      zona_id: "referencia-1",
      perdida: false,
      t_s: [0.0, 0.1, 0.204, 0.331],
      x_px: [41.0, 43.74, 44.813, 42.811],
      y_px: [186.5, 186.486, 185.808, 184.747],
    },
  ],
};

function conServidor(extra: Record<string, ReturnType<typeof ok>> = {}): FetchDoble {
  const doble = crearFetchDoble({
    [`GET /api/edificios/${EDIFICIO}/historial`]: ok(HISTORIAL),
    [`GET /api/edificios/${EDIFICIO}`]: ok({ id: EDIFICIO, nombre: "Torre A · maqueta", mediciones: MEDICIONES }),
    "GET /api/mediciones/med-tras/formas": ok(FORMAS),
    "GET /api/mediciones/med-base/formas": error(404, "La medición no tiene formas guardadas."),
    ...extra,
  });
  vi.stubGlobal("fetch", doble);
  return doble;
}

const opacidad = (curva: string) => Number(document.querySelector(`[data-curva="${curva}"]`)?.getAttribute("opacity"));

test("el_deslizador_cambia_entre_antes_y_ahora", async () => {
  conServidor();
  render(<Pulso edificioId={EDIFICIO} />);

  await waitFor(() => expect(screen.queryByRole("slider", { name: /antes y ahora/i })).not.toBeNull());
  const deslizador = screen.getByRole("slider", { name: /antes y ahora/i }) as HTMLInputElement;
  // Empieza con las dos curvas superpuestas, igual de visibles.
  expect(deslizador.getAttribute("aria-valuetext")).toMatch(/superpuest/i);
  expect(opacidad("antes")).toBe(1);
  expect(opacidad("ahora")).toBe(1);

  fireEvent.change(deslizador, { target: { value: "0" } });
  expect(deslizador.getAttribute("aria-valuetext")).toMatch(/^antes/i);
  expect(opacidad("antes")).toBe(1);
  expect(opacidad("ahora")).toBeLessThan(0.5);

  fireEvent.change(deslizador, { target: { value: "100" } });
  expect(deslizador.getAttribute("aria-valuetext")).toMatch(/^ahora/i);
  expect(opacidad("ahora")).toBe(1);
  expect(opacidad("antes")).toBeLessThan(0.5);
});

test("el_veredicto_anulada_no_muestra_frecuencia", async () => {
  conServidor();
  render(<Pulso edificioId={EDIFICIO} medicionId="med-anulada" />);

  await waitFor(() =>
    expect(screen.queryByText("No se pudo separar el movimiento de la cámara: medición anulada")).not.toBeNull(),
  );
  expect(screen.getByText(ANULADA.camara?.explicacion as string)).toBeTruthy();
  // Ni la frecuencia cruda ni ninguna otra se presenta como de la torre.
  expect(document.body.textContent).not.toMatch(/4\.21/);
  const ahora = screen.getByRole("group", { name: /^ahora/i });
  expect(within(ahora).getByText(/sin frecuencia/i)).toBeTruthy();
  expect(within(ahora).queryByText(/\d\s*Hz/)).toBeNull();
  expect(document.querySelector('[data-curva="ahora"]')).toBeNull();
});

test("la_linea_de_tiempo_muestra_rechazadas_y_eventos", async () => {
  conServidor();
  render(<Pulso edificioId={EDIFICIO} />);

  await waitFor(() => expect(screen.queryByRole("group", { name: /pruebas del edificio/i })).not.toBeNull());
  const linea = screen.getByRole("group", { name: /pruebas del edificio/i });
  const puntos = within(linea).getAllByRole("button");
  expect(puntos).toHaveLength(4);
  expect(puntos.filter((p) => /rechazada/i.test(p.getAttribute("aria-label") ?? ""))).toHaveLength(1);
  expect(puntos.filter((p) => /aceptada/i.test(p.getAttribute("aria-label") ?? ""))).toHaveLength(3);
  // La rechazada se distingue por forma y por texto, no solo por color.
  expect(linea.querySelectorAll('[data-marca="rechazada"]')).toHaveLength(1);
  expect(within(linea).getAllByText(/rechazada/i).length).toBeGreaterThan(0);
  expect(within(linea).getAllByText(/simulacro de sismo/i).length).toBeGreaterThan(0);
  expect(screen.getByText(/3 aceptadas/i)).toBeTruthy();
  expect(screen.getByText(/1 rechazada/i)).toBeTruthy();
});

test("tocar_un_punto_cambia_la_comparacion", async () => {
  conServidor();
  render(<Pulso edificioId={EDIFICIO} />);

  await waitFor(() => expect(screen.queryByRole("group", { name: /^ahora/i })).not.toBeNull());
  // Sin tocar nada: la última aceptada contra la línea base.
  expect(within(screen.getByRole("group", { name: /^ahora/i })).getByText("3.40")).toBeTruthy();
  expect(within(screen.getByRole("group", { name: /^caída/i })).getByText("19.0")).toBeTruthy();

  const linea = screen.getByRole("group", { name: /pruebas del edificio/i });
  fireEvent.click(within(linea).getAllByRole("button")[1]);

  expect(within(screen.getByRole("group", { name: /^ahora/i })).getByText("4.10")).toBeTruthy();
  expect(within(screen.getByRole("group", { name: /^antes/i })).getByText("4.20")).toBeTruthy();
  expect(within(screen.getByRole("group", { name: /^antes/i })).getByText(/primera prueba/i)).toBeTruthy();
  expect(within(screen.getByRole("group", { name: /^caída/i })).getByText("2.4")).toBeTruthy();
  expect(within(linea).getAllByRole("button")[1].getAttribute("aria-pressed")).toBe("true");
});

test("el_movimiento_ampliado_lleva_su_factor", async () => {
  conServidor();
  render(<Pulso edificioId={EDIFICIO} />);

  await waitFor(() => expect(screen.queryByText(/movimiento ampliado ×5/i)).not.toBeNull());
  fireEvent.click(screen.getByRole("button", { name: "×20" }));
  expect(screen.getByText(/movimiento ampliado ×20/i)).toBeTruthy();
  expect(screen.queryByText(/movimiento ampliado ×5/i)).toBeNull();

  // A escala real no se dice «ampliado».
  fireEvent.click(screen.getByRole("button", { name: "×1" }));
  expect(screen.queryByText(/movimiento ampliado/i)).toBeNull();
  expect(screen.getByText(/movimiento a escala real/i)).toBeTruthy();
});
