import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { abrirEvento, ErrorApi, MENSAJE_SIN_CONEXION } from "./cliente";
import {
  crearFetchDoble,
  EDIFICIO_DETALLE,
  EDIFICIO_ROJO,
  EDIFICIO_SIN_LINEA_BASE,
  error,
  ESTADO_ROJO,
  EVENTO_ABIERTO,
  EVENTO_CERRADO,
  INFORME,
  MEDICION_DANADA,
  MEDICION_SANA,
  NODO_ESTADO,
  NODO_PROGRESO,
  ok,
  PRIORIDAD,
  StreamDoble,
} from "./dobles";
import {
  reiniciarDatosParaPruebas,
  useEdificio,
  useEdificios,
  useEventoAbierto,
  useInforme,
  useNodo,
  usePrioridad,
  useStream,
} from "./ganchos";

beforeEach(() => {
  StreamDoble.reiniciar();
  vi.stubGlobal("EventSource", StreamDoble);
});

afterEach(() => {
  cleanup();
  reiniciarDatosParaPruebas();
  vi.unstubAllGlobals();
});

test("un_evento_estado_del_stream_actualiza_el_edificio", async () => {
  const fetchDoble = crearFetchDoble({ "GET /api/edificios": ok([EDIFICIO_SIN_LINEA_BASE]) });
  vi.stubGlobal("fetch", fetchDoble);

  const { result } = renderHook(() => useEdificios());
  await waitFor(() => expect(result.current.estado).toBe("datos"));
  expect(result.current.datos?.[0].estado.color).toBe("gris");
  expect(result.current.datos?.[0].estado.caida_pct).toBeNull();

  act(() => StreamDoble.actual.emitir("estado", ESTADO_ROJO));

  expect(result.current.estado).toBe("datos");
  expect(result.current.datos?.[0].id).toBe(ESTADO_ROJO.edificio_id);
  expect(result.current.datos?.[0].estado).toEqual(ESTADO_ROJO);
  // El estado llegó por el stream: no se volvió a pedir la lista.
  expect(fetchDoble.llamadas).toEqual(["GET /api/edificios"]);
});

test("error_de_red_se_expone_como_estado_de_error", async () => {
  vi.stubGlobal("fetch", crearFetchDoble({ "GET /api/edificios": { falloDeRed: true } }));

  const { result } = renderHook(() => useEdificios());
  expect(result.current.estado).toBe("cargando");

  await waitFor(() => expect(result.current.estado).toBe("error"));
  expect(result.current.error).toBe(MENSAJE_SIN_CONEXION);
  expect(result.current.datos).toBeNull();
});

test("lista_vacia_se_expone_como_vacio", async () => {
  vi.stubGlobal("fetch", crearFetchDoble({ "GET /api/edificios": ok([]) }));

  const { result } = renderHook(() => useEdificios());
  expect(result.current.estado).toBe("cargando");

  await waitFor(() => expect(result.current.estado).toBe("vacio"));
  expect(result.current.datos).toEqual([]);
  expect(result.current.error).toBeNull();
});

test("sin_evento_abierto_el_servidor_responde_null_y_el_gancho_dice_vacio", async () => {
  vi.stubGlobal("fetch", crearFetchDoble({ "GET /api/eventos/abierto": ok(null) }));

  const { result } = renderHook(() => useEventoAbierto());

  await waitFor(() => expect(result.current.estado).toBe("vacio"));
  expect(result.current.datos).toBeNull();
  expect(result.current.error).toBeNull();
});

test("al_llegar_evento_se_vuelve_a_pedir_la_lista_de_edificios", async () => {
  const fetchDoble = crearFetchDoble({
    "GET /api/edificios": ok([EDIFICIO_ROJO]),
    "GET /api/eventos/abierto": ok(null),
  });
  vi.stubGlobal("fetch", fetchDoble);

  const { result } = renderHook(() => ({ edificios: useEdificios(), evento: useEventoAbierto() }));
  await waitFor(() => expect(result.current.edificios.estado).toBe("datos"));
  await waitFor(() => expect(result.current.evento.estado).toBe("vacio"));

  const pendiente = {
    ...EDIFICIO_ROJO,
    estado: {
      ...ESTADO_ROJO,
      color: "gris" as const,
      texto: "Pendiente de medir tras el sismo" as const,
      caida_pct: null,
      u_pct: null,
      prioridad: null,
    },
  };
  fetchDoble.responder("GET /api/edificios", ok([pendiente]));
  act(() => StreamDoble.actual.emitir("evento", EVENTO_ABIERTO));

  // El evento abierto llega en el mensaje; los estados de todos se piden de nuevo.
  expect(result.current.evento.datos).toEqual(EVENTO_ABIERTO);
  await waitFor(() => expect(result.current.edificios.datos?.[0].estado.color).toBe("gris"));
  expect(result.current.edificios.datos?.[0].estado.caida_pct).toBeNull();
  expect(fetchDoble.llamadas.filter((l) => l === "GET /api/edificios")).toHaveLength(2);

  act(() => StreamDoble.actual.emitir("evento", EVENTO_CERRADO));
  expect(result.current.evento.estado).toBe("vacio");
});

test("un_estado_de_un_edificio_desconocido_vuelve_a_pedir_la_lista", async () => {
  const fetchDoble = crearFetchDoble({ "GET /api/edificios": ok([EDIFICIO_SIN_LINEA_BASE]) });
  vi.stubGlobal("fetch", fetchDoble);
  const { result } = renderHook(() => useEdificios());
  await waitFor(() => expect(result.current.estado).toBe("datos"));

  act(() => StreamDoble.actual.emitir("estado", { ...ESTADO_ROJO, edificio_id: "edi-nuevo" }));

  await waitFor(() => expect(fetchDoble.llamadas).toHaveLength(2));
  expect(result.current.datos?.[0].estado.color).toBe("gris");
});

test("una_medicion_del_stream_se_agrega_al_historial_del_edificio", async () => {
  const sinDanada = { ...EDIFICIO_DETALLE, mediciones: [MEDICION_SANA] };
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({ [`GET /api/edificios/${sinDanada.id}`]: ok(sinDanada) }),
  );
  const { result } = renderHook(() => useEdificio(sinDanada.id));
  await waitFor(() => expect(result.current.estado).toBe("datos"));

  act(() => StreamDoble.actual.emitir("medicion", MEDICION_DANADA));
  act(() => StreamDoble.actual.emitir("medicion", MEDICION_DANADA));

  expect(result.current.datos?.mediciones.map((m) => m.id)).toEqual(["med-sana", "med-danada"]);
});

test("el_stream_se_abre_una_sola_vez_aunque_lo_usen_varios_ganchos", async () => {
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({ "GET /api/edificios": ok([]), "GET /api/eventos/abierto": ok(null) }),
  );

  const { result } = renderHook(() => {
    useEdificios();
    useEventoAbierto();
    useStream();
    return useStream();
  });
  renderHook(() => useStream());
  await waitFor(() => expect(StreamDoble.instancias).toHaveLength(1));
  expect(StreamDoble.actual.url).toBe("/api/stream");

  expect(result.current).toBe("conectando");
  act(() => StreamDoble.actual.abrir());
  expect(result.current).toBe("abierto");
  expect(StreamDoble.instancias).toHaveLength(1);
});

test("tras_un_corte_se_reconecta_solo_y_vuelve_a_pedir_edificios_y_evento_abierto", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  try {
    const fetchDoble = crearFetchDoble({
      "GET /api/edificios": ok([EDIFICIO_SIN_LINEA_BASE]),
      "GET /api/eventos/abierto": ok(null),
    });
    vi.stubGlobal("fetch", fetchDoble);
    const { result } = renderHook(() => ({
      conexion: useStream(),
      edificios: useEdificios(),
      evento: useEventoAbierto(),
    }));
    await waitFor(() => expect(result.current.edificios.estado).toBe("datos"));
    act(() => StreamDoble.actual.abrir());

    // El navegador se rindió (CLOSED): el cliente abre una conexión nueva tras la espera.
    act(() => StreamDoble.actual.cortar(true));
    expect(result.current.conexion).toBe("reconectando");
    expect(StreamDoble.instancias).toHaveLength(1);
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(StreamDoble.instancias).toHaveLength(2);

    fetchDoble.responder("GET /api/edificios", ok([EDIFICIO_ROJO]));
    fetchDoble.responder("GET /api/eventos/abierto", ok(EVENTO_ABIERTO));
    act(() => StreamDoble.actual.abrir());

    expect(result.current.conexion).toBe("abierto");
    await waitFor(() => expect(result.current.edificios.datos?.[0].estado.color).toBe("rojo"));
    await waitFor(() => expect(result.current.evento.datos).toEqual(EVENTO_ABIERTO));
  } finally {
    vi.useRealTimers();
  }
});

test("el_detail_del_servidor_es_el_mensaje_de_error", async () => {
  const detalle = "No existe el edificio edi-desconocido.";
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({
      "GET /api/edificios/edi-desconocido": error(404, detalle),
      "POST /api/eventos": error(409, "Ya hay un evento abierto."),
    }),
  );

  const { result } = renderHook(() => useEdificio("edi-desconocido"));
  await waitFor(() => expect(result.current.estado).toBe("error"));
  expect(result.current.error).toBe(detalle);

  const fallo = await abrirEvento("Sismo de prueba").catch((e: unknown) => e);
  expect(fallo).toBeInstanceOf(ErrorApi);
  expect((fallo as ErrorApi).status).toBe(409);
  expect((fallo as ErrorApi).message).toBe("Ya hay un evento abierto.");
});

test("prioridad_e_informe_sin_evento_o_sin_generar_son_vacio_y_con_datos_son_datos", async () => {
  const fetchDoble = crearFetchDoble({
    "GET /api/eventos/evt-prueba/prioridad": ok(PRIORIDAD),
    "GET /api/eventos/evt-prueba/informe": error(404, "Aún no se ha generado un informe."),
  });
  vi.stubGlobal("fetch", fetchDoble);

  const sinEvento = renderHook(() => ({ p: usePrioridad(null), i: useInforme(null) }));
  expect(sinEvento.result.current.p.estado).toBe("vacio");
  expect(sinEvento.result.current.i.estado).toBe("vacio");
  expect(fetchDoble.llamadas).toEqual([]);

  const { result } = renderHook(() => ({ p: usePrioridad("evt-prueba"), i: useInforme("evt-prueba") }));
  await waitFor(() => expect(result.current.p.estado).toBe("datos"));
  expect(result.current.p.datos?.orden[0].caida_pct).toBe(19.0);
  await waitFor(() => expect(result.current.i.estado).toBe("vacio"));

  fetchDoble.responder("GET /api/eventos/evt-prueba/informe", ok(INFORME));
  act(() => result.current.i.recargar());
  await waitFor(() => expect(result.current.i.estado).toBe("datos"));
  expect(result.current.i.datos?.aviso_tamizaje).toContain("tamizaje");
});

test("el_nodo_expone_su_estado_y_el_avance_que_llega_por_el_stream", async () => {
  vi.stubGlobal("fetch", crearFetchDoble({ "GET /api/nodo/estado": ok(NODO_ESTADO) }));
  const { result } = renderHook(() => useNodo());
  expect(result.current.estado).toBe("cargando");
  expect(result.current.progreso).toBeNull();
  await waitFor(() => expect(result.current.estado).toBe("datos"));

  act(() => StreamDoble.actual.emitir("nodo_progreso", NODO_PROGRESO));
  expect(result.current.progreso).toEqual(NODO_PROGRESO);

  act(() => StreamDoble.actual.emitir("medicion", MEDICION_SANA));
  expect(result.current.progreso).toBeNull();
});

test("el_nodo_apagado_es_vacio_no_error", async () => {
  vi.stubGlobal(
    "fetch",
    crearFetchDoble({ "GET /api/nodo/estado": error(404, "El nodo local está apagado (NODO_LOCAL=off).") }),
  );
  const { result } = renderHook(() => useNodo());
  await waitFor(() => expect(result.current.estado).toBe("vacio"));
});

test("ningun_archivo_de_la_app_importa_los_dobles", () => {
  const fuentes = import.meta.glob<string>("/src/**/*.{ts,tsx}", {
    query: "?raw",
    import: "default",
    eager: true,
  });
  const rutas = Object.keys(fuentes);
  expect(rutas).toContain("/src/main.tsx");
  const infractores = rutas.filter(
    (ruta) =>
      !/\.test\.tsx?$/.test(ruta) &&
      !ruta.endsWith("/lib/datos/dobles.ts") &&
      /from\s+["'][^"']*\/dobles["']|import\(["'][^"']*\/dobles["']\)/.test(fuentes[ruta]),
  );
  expect(infractores).toEqual([]);
});
