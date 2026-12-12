// Dobles para pruebas: respuestas de ejemplo copiadas de app/fixtures/ (rama del contrato, PU-002).
// SOLO PARA PRUEBAS. Son datos sintéticos (origen: sintetico, demo_data: true), no mediciones
// de ningún edificio. La app nunca los importa: este módulo se niega a cargarse fuera de vitest
// y datos.test.tsx comprueba que ningún archivo de la app lo importe.
import type {
  Edificio,
  EdificioDetalle,
  Estado,
  EventoSismico,
  Informe,
  Medicion,
  NodoEstado,
  NodoProgreso,
  NombreEventoStream,
  Prioridad,
  Referencia,
  ReferenciaComparada,
  Zonas,
} from "./tipos";

if (import.meta.env.MODE !== "test") {
  throw new Error("web/src/lib/datos/dobles.ts es solo para pruebas; la app no debe importarlo.");
}

/** app/fixtures/edificio.json */
export const EDIFICIO_SIN_LINEA_BASE: Edificio = {
  "nombre": "Torre de prueba · maqueta",
  "tipo_uso": "otro",
  "pisos": 3,
  "lat": 19.4326,
  "lon": -99.1332,
  "es_maqueta": true,
  "demo_data": true,
  "id": "edi-prueba-a",
  "linea_base_id": null,
  "estado": {
    "edificio_id": "edi-prueba-a",
    "color": "gris",
    "caida_pct": null,
    "u_pct": null,
    "texto": "Sin línea base",
    "nota": null,
    "prioridad": null,
    "calculado_con": {
      "linea_base_id": null,
      "medicion_id": null
    }
  }
};

/** app/fixtures/estado_rojo.json */
export const ESTADO_ROJO: Estado = {
  "edificio_id": "edi-prueba-a",
  "color": "rojo",
  "caida_pct": 19.0,
  "u_pct": 1.7,
  "texto": "Revisar primero",
  "nota": null,
  "prioridad": 1,
  "calculado_con": {
    "linea_base_id": "med-sana",
    "medicion_id": "med-danada"
  }
};

/** app/fixtures/estado_sin_linea_base.json */
export const ESTADO_SIN_LINEA_BASE: Estado = {
  "edificio_id": "edi-prueba-a",
  "color": "gris",
  "caida_pct": null,
  "u_pct": null,
  "texto": "Sin línea base",
  "nota": null,
  "prioridad": null,
  "calculado_con": {
    "linea_base_id": null,
    "medicion_id": null
  }
};

/** app/fixtures/evento_sismico.json */
export const EVENTO_ABIERTO: EventoSismico = {
  "nombre": "Sismo de prueba",
  "id": "evt-prueba",
  "iniciado_en": "2026-12-12T08:05:00Z",
  "cerrado_en": null
};

/** app/fixtures/medicion_sana.json */
export const MEDICION_SANA: Medicion = {
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:00:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 5,
  "f0_hz": 4.2,
  "incertidumbre_hz": 0.05,
  "calidad": 0.91,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 4.2,
      "amplitud_px": 0.4
    },
    {
      "piso": 2,
      "f_hz": 4.2,
      "amplitud_px": 0.9
    },
    {
      "piso": 3,
      "f_hz": 4.2,
      "amplitud_px": 1.5
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      0.75,
      1.0,
      1.25,
      1.5,
      1.75,
      2.0,
      2.25,
      2.5,
      2.75,
      3.0,
      3.25,
      3.5,
      3.75,
      4.0,
      4.25,
      4.5,
      4.75,
      5.0,
      5.25,
      5.5,
      5.75,
      6.0,
      6.25,
      6.5,
      6.75,
      7.0,
      7.25,
      7.5,
      7.75,
      8.0,
      8.25,
      8.5,
      8.75,
      9.0,
      9.25,
      9.5,
      9.75,
      10.0,
      10.25,
      10.5,
      10.75,
      11.0,
      11.25,
      11.5,
      11.75,
      12.0
    ],
    "cruda": [
      0.069,
      0.127,
      0.318,
      0.9515,
      0.5104,
      0.1754,
      0.086,
      0.0531,
      0.038,
      0.0299,
      0.0255,
      0.0233,
      0.0235,
      0.0286,
      0.0587,
      0.1226,
      0.0379,
      0.0217,
      0.017,
      0.015,
      0.0138,
      0.0131,
      0.0126,
      0.0123,
      0.012,
      0.0118,
      0.0116,
      0.0114,
      0.0113,
      0.0112,
      0.0111,
      0.011,
      0.0109,
      0.0109,
      0.0108,
      0.0107,
      0.0107,
      0.0106,
      0.0106,
      0.0106,
      0.0105,
      0.0105,
      0.0105,
      0.0105,
      0.0104,
      0.0104,
      0.0104
    ],
    "compensada": [
      0.0116,
      0.0119,
      0.0122,
      0.0126,
      0.0131,
      0.0137,
      0.0146,
      0.0159,
      0.0177,
      0.0206,
      0.0254,
      0.0343,
      0.0539,
      0.11,
      0.37,
      0.91,
      0.21,
      0.0792,
      0.044,
      0.03,
      0.0231,
      0.0193,
      0.0169,
      0.0153,
      0.0142,
      0.0134,
      0.0129,
      0.0124,
      0.0121,
      0.0118,
      0.0116,
      0.0114,
      0.0112,
      0.0111,
      0.011,
      0.0109,
      0.0108,
      0.0107,
      0.0107,
      0.0106,
      0.0106,
      0.0105,
      0.0105,
      0.0105,
      0.0104,
      0.0104,
      0.0104
    ]
  },
  "id": "med-sana",
  "evento_id": null
};

/** app/fixtures/medicion_danada.json */
export const MEDICION_DANADA: Medicion = {
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:12:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 5,
  "f0_hz": 3.4,
  "incertidumbre_hz": 0.05,
  "calidad": 0.87,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 3.4,
      "amplitud_px": 0.4
    },
    {
      "piso": 2,
      "f_hz": 3.4,
      "amplitud_px": 0.9
    },
    {
      "piso": 3,
      "f_hz": 3.4,
      "amplitud_px": 1.5
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      0.75,
      1.0,
      1.25,
      1.5,
      1.75,
      2.0,
      2.25,
      2.5,
      2.75,
      3.0,
      3.25,
      3.5,
      3.75,
      4.0,
      4.25,
      4.5,
      4.75,
      5.0,
      5.25,
      5.5,
      5.75,
      6.0,
      6.25,
      6.5,
      6.75,
      7.0,
      7.25,
      7.5,
      7.75,
      8.0,
      8.25,
      8.5,
      8.75,
      9.0,
      9.25,
      9.5,
      9.75,
      10.0,
      10.25,
      10.5,
      10.75,
      11.0,
      11.25,
      11.5,
      11.75,
      12.0
    ],
    "cruda": [
      0.0691,
      0.1272,
      0.3182,
      0.9518,
      0.5107,
      0.1759,
      0.0868,
      0.0544,
      0.0403,
      0.0347,
      0.0384,
      0.0804,
      0.1013,
      0.0352,
      0.0225,
      0.0182,
      0.0161,
      0.0148,
      0.014,
      0.0133,
      0.0129,
      0.0125,
      0.0122,
      0.012,
      0.0118,
      0.0116,
      0.0114,
      0.0113,
      0.0112,
      0.0111,
      0.011,
      0.0109,
      0.0109,
      0.0108,
      0.0108,
      0.0107,
      0.0107,
      0.0106,
      0.0106,
      0.0106,
      0.0105,
      0.0105,
      0.0105,
      0.0104,
      0.0104,
      0.0104,
      0.0104
    ],
    "compensada": [
      0.0127,
      0.0132,
      0.0139,
      0.0148,
      0.0162,
      0.0182,
      0.0213,
      0.0267,
      0.037,
      0.0606,
      0.1333,
      0.51,
      0.7023,
      0.1652,
      0.0688,
      0.0402,
      0.0283,
      0.0222,
      0.0187,
      0.0165,
      0.0151,
      0.0141,
      0.0133,
      0.0128,
      0.0123,
      0.012,
      0.0117,
      0.0115,
      0.0113,
      0.0112,
      0.0111,
      0.011,
      0.0109,
      0.0108,
      0.0107,
      0.0107,
      0.0106,
      0.0106,
      0.0105,
      0.0105,
      0.0104,
      0.0104,
      0.0104,
      0.0104,
      0.0103,
      0.0103,
      0.0103
    ]
  },
  "id": "med-danada",
  "evento_id": "evt-prueba"
};

/** app/fixtures/medicion_rechazada.json */
export const MEDICION_RECHAZADA: Medicion = {
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:10:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 2,
  "f0_hz": null,
  "incertidumbre_hz": null,
  "calidad": 0.21,
  "aceptada": false,
  "motivo_rechazo": "Solo se detectaron 2 golpes válidos; se necesitan al menos 3.",
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": null,
      "amplitud_px": 0.1
    },
    {
      "piso": 2,
      "f_hz": null,
      "amplitud_px": 0.2
    },
    {
      "piso": 3,
      "f_hz": null,
      "amplitud_px": 0.3
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      0.75,
      1.0,
      1.25,
      1.5,
      1.75,
      2.0,
      2.25,
      2.5,
      2.75,
      3.0,
      3.25,
      3.5,
      3.75,
      4.0,
      4.25,
      4.5,
      4.75,
      5.0,
      5.25,
      5.5,
      5.75,
      6.0,
      6.25,
      6.5,
      6.75,
      7.0,
      7.25,
      7.5,
      7.75,
      8.0,
      8.25,
      8.5,
      8.75,
      9.0,
      9.25,
      9.5,
      9.75,
      10.0,
      10.25,
      10.5,
      10.75,
      11.0,
      11.25,
      11.5,
      11.75,
      12.0
    ],
    "cruda": [
      0.0688,
      0.1268,
      0.3177,
      0.9512,
      0.51,
      0.175,
      0.0855,
      0.0525,
      0.0371,
      0.0288,
      0.0238,
      0.0206,
      0.0186,
      0.0176,
      0.0189,
      0.0232,
      0.0158,
      0.014,
      0.0132,
      0.0127,
      0.0124,
      0.0121,
      0.0119,
      0.0117,
      0.0115,
      0.0114,
      0.0113,
      0.0112,
      0.0111,
      0.011,
      0.0109,
      0.0108,
      0.0108,
      0.0107,
      0.0107,
      0.0106,
      0.0106,
      0.0106,
      0.0105,
      0.0105,
      0.0105,
      0.0105,
      0.0104,
      0.0104,
      0.0104,
      0.0104,
      0.0104
    ],
    "compensada": [
      0.0101,
      0.0102,
      0.0102,
      0.0102,
      0.0102,
      0.0103,
      0.0104,
      0.0105,
      0.0106,
      0.0108,
      0.0112,
      0.0119,
      0.0135,
      0.018,
      0.0388,
      0.082,
      0.026,
      0.0155,
      0.0127,
      0.0116,
      0.0111,
      0.0107,
      0.0106,
      0.0104,
      0.0103,
      0.0103,
      0.0102,
      0.0102,
      0.0102,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.0101,
      0.01,
      0.01,
      0.01,
      0.01,
      0.01,
      0.01,
      0.01,
      0.01
    ]
  },
  "id": "med-rechazada",
  "evento_id": "evt-prueba"
};

/** app/fixtures/informe.json */
export const INFORME: Informe = {
  "evento_id": "evt-prueba",
  "generado_en": "2026-12-12T08:15:00Z",
  "redaccion": "plantilla",
  "demo_data": true,
  "orden": [
    {
      "prioridad": 1,
      "edificio_id": "edi-prueba-a",
      "nombre": "Torre de prueba · maqueta",
      "tipo_uso": "otro",
      "demo_data": true,
      "color": "rojo",
      "texto": "Revisar primero",
      "caida_pct": 19.0,
      "u_pct": 1.7,
      "f_base_hz": 4.2,
      "incertidumbre_base_hz": 0.05,
      "f_actual_hz": 3.4,
      "incertidumbre_actual_hz": 0.05,
      "porque": "Su frecuencia natural bajó 19.0 % respecto a su línea base (de 4.2 Hz a 3.4 Hz), más que la incertidumbre de la medición (1.7 %)."
    }
  ],
  "texto": "Orden de inspección sugerido tras «Sismo de prueba»: 1 edificio por revisar primero. Los umbrales de 5 % y 15 % son umbrales de demostración, sin calibrar. Datos sintéticos de prueba.",
  "aviso_tamizaje": "Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural."
};

/** app/fixtures/referencia.json */
export const REFERENCIA: Referencia = {
  "id": "ref-prueba",
  "edificio_id": "edi-prueba-a",
  "instrumento": "acelerómetro (valor sintético de prueba)",
  "f0_hz": 4.18,
  "tomada_en": "2026-12-12T08:01:00Z",
  "medicion_id": "med-sana"
};

/** app/fixtures/zonas.json */
export const ZONAS: Zonas = {
  "pisos": [
    {
      "x": 560,
      "y": 420,
      "ancho": 160,
      "alto": 60,
      "n": 1
    },
    {
      "x": 560,
      "y": 300,
      "ancho": 160,
      "alto": 60,
      "n": 2
    },
    {
      "x": 560,
      "y": 180,
      "ancho": 160,
      "alto": 60,
      "n": 3
    }
  ],
  "referencias": [
    {
      "x": 120,
      "y": 520,
      "ancho": 120,
      "alto": 80
    },
    {
      "x": 1040,
      "y": 520,
      "ancho": 120,
      "alto": 80
    },
    {
      "x": 1040,
      "y": 380,
      "ancho": 120,
      "alto": 80
    }
  ]
};

// --- Combinaciones de los fixtures anteriores (ejemplos de docs/CONTRATO.md) ---

/** El edificio con línea base sana y una medición dañada: rojo. */
export const EDIFICIO_ROJO: Edificio = {
  ...EDIFICIO_SIN_LINEA_BASE,
  linea_base_id: MEDICION_SANA.id,
  estado: ESTADO_ROJO,
};

export const EDIFICIO_DETALLE: EdificioDetalle = {
  ...EDIFICIO_ROJO,
  mediciones: [MEDICION_SANA, MEDICION_RECHAZADA, MEDICION_DANADA],
};

export const EVENTO_CERRADO: EventoSismico = {
  ...EVENTO_ABIERTO,
  cerrado_en: "2026-12-12T09:00:00Z",
};

export const PRIORIDAD: Prioridad = {
  evento_id: EVENTO_ABIERTO.id,
  orden: INFORME.orden.map(({ porque: _porque, ...renglon }) => renglon),
  sin_medir: [
    {
      edificio_id: "edi-prueba-b",
      nombre: "Torre de prueba B · maqueta",
      tipo_uso: "otro",
      demo_data: true,
    },
  ],
};

export const REFERENCIA_COMPARADA: ReferenciaComparada = {
  ...REFERENCIA,
  f0_camara_hz: 4.2,
  diferencia_hz: 0.02,
  diferencia_pct: 0.5,
};

export const NODO_ESTADO: NodoEstado = {
  camara_disponible: true,
  fuente: "camara",
  grabada_en: null,
  ancho_px: 1280,
  alto_px: 720,
  fps_real: 30.0,
  fps_suficiente: true,
  luz_suficiente: true,
  zonas: ZONAS,
  midiendo: false,
  edificio_id: null,
  avisos: [],
  ultimo_error: null,
};

export const NODO_PROGRESO: NodoProgreso = {
  t_s: 3.2,
  por_piso_px: [0.12, -0.31, 0.58],
  cruda_px: 2.4,
  golpes_detectados: 1,
  restante_s: 16.8,
};

// --- Doble de fetch ---

/** Lo que responde una ruta: un cuerpo JSON (200), o estado y cuerpo, o un fallo de red. */
export type RespuestaDoble =
  | { status: number; cuerpo: unknown }
  | { falloDeRed: true }
  | (() => RespuestaDoble);

export interface FetchDoble {
  (entrada: RequestInfo | URL, init?: RequestInit): Promise<Response>;
  /** Peticiones recibidas, como "GET /api/edificios". */
  llamadas: string[];
  /** Cambia o agrega la respuesta de una ruta. */
  responder(ruta: string, respuesta: RespuestaDoble): void;
}

/**
 * Sustituto de fetch. Las llaves son "MÉTODO /api/ruta" (sin parámetros de consulta).
 * Una ruta sin respuesta contesta 404 con detail, como el servidor.
 */
export function crearFetchDoble(rutas: Record<string, RespuestaDoble> = {}): FetchDoble {
  const tabla = new Map(Object.entries(rutas));
  const llamadas: string[] = [];
  const doble = async (entrada: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const url = typeof entrada === "string" ? entrada : entrada instanceof URL ? entrada.href : entrada.url;
    const clave = `${(init?.method ?? "GET").toUpperCase()} ${url.split("?")[0]}`;
    llamadas.push(clave);
    let respuesta = tabla.get(clave) ?? { status: 404, cuerpo: { detail: `Sin doble para ${clave}.` } };
    while (typeof respuesta === "function") respuesta = respuesta();
    if ("falloDeRed" in respuesta) throw new TypeError("Failed to fetch");
    return new Response(JSON.stringify(respuesta.cuerpo), {
      status: respuesta.status,
      headers: { "Content-Type": "application/json" },
    });
  };
  return Object.assign(doble, {
    llamadas,
    responder(ruta: string, respuesta: RespuestaDoble) {
      tabla.set(ruta, respuesta);
    },
  });
}

/** Atajo: respuesta 200 con ese cuerpo. */
export function ok(cuerpo: unknown): RespuestaDoble {
  return { status: 200, cuerpo };
}

/** Atajo: error con detail, como responde el servidor. */
export function error(status: number, detail: string): RespuestaDoble {
  return { status, cuerpo: { detail } };
}

// --- Doble de EventSource ---

type Oyente = (evento: MessageEvent) => void;

/** Sustituto de EventSource para pruebas: `emitir` entrega un evento del stream. */
export class StreamDoble {
  static instancias: StreamDoble[] = [];
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;

  url: string;
  readyState = 0;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  private oyentes = new Map<string, Set<Oyente>>();

  constructor(url: string) {
    this.url = url;
    StreamDoble.instancias.push(this);
  }

  /** La instancia viva más reciente. */
  static get actual(): StreamDoble {
    const ultima = StreamDoble.instancias.at(-1);
    if (!ultima) throw new Error("Nadie ha abierto el stream todavía.");
    return ultima;
  }

  static reiniciar(): void {
    StreamDoble.instancias = [];
  }

  addEventListener(tipo: string, oyente: Oyente): void {
    if (!this.oyentes.has(tipo)) this.oyentes.set(tipo, new Set());
    this.oyentes.get(tipo)?.add(oyente);
  }

  removeEventListener(tipo: string, oyente: Oyente): void {
    this.oyentes.get(tipo)?.delete(oyente);
  }

  close(): void {
    this.readyState = StreamDoble.CLOSED;
  }

  /** El servidor aceptó la conexión. */
  abrir(): void {
    this.readyState = StreamDoble.OPEN;
    this.onopen?.();
  }

  /** Se cortó la conexión. Con `definitivo`, el navegador ya no reintenta por su cuenta. */
  cortar(definitivo = false): void {
    this.readyState = definitivo ? StreamDoble.CLOSED : StreamDoble.CONNECTING;
    this.onerror?.();
  }

  /** Entrega un evento con su `data` en JSON, como lo manda el servidor. */
  emitir(tipo: NombreEventoStream, datos: unknown): void {
    const mensaje = new MessageEvent(tipo, { data: JSON.stringify(datos) });
    for (const oyente of this.oyentes.get(tipo) ?? []) oyente(mensaje);
  }
}
