// Cliente propio de la pantalla «Tomar pulso»: historial del edificio (docs/historial.md), formas de una
// medición (docs/formas.md) y el bloque `camara` de la Medicion (docs/CONTRATO.md, «Camara»).
// Ningún número de la pantalla se calcula aquí: todos salen de estas respuestas.
import { useCallback, useEffect, useRef, useState } from "react";

import {
  alRecibir,
  ErrorApi,
  MENSAJE_SIN_CONEXION,
  type Color,
  type EventoSismico,
  type Medicion,
  type Origen,
  type Rectangulo,
  type TextoEstado,
  type TiempoUtc,
} from "../../../lib/datos";

// --- Camara (docs/CONTRATO.md) ---

export type DecisionCamara = "quieta" | "compensada" | "anulada";

export interface Camara {
  movimiento_px: number;
  rotacion_grados: number;
  residuo_px: number;
  f_camara_hz: number | null;
  decision: DecisionCamara;
  explicacion: string;
}

/** La Medicion con su veredicto de cámara; `camara` falta o es null en las anteriores a ese bloque. */
export type MedicionConCamara = Medicion & { camara?: Camara | null };

// --- Historial (docs/historial.md) ---

export interface EstadoDeEntrada {
  color: Color;
  caida_pct: number | null;
  u_pct: number | null;
  texto: TextoEstado;
  nota: string | null;
  calculado_con: { linea_base_id: string | null; medicion_id: string | null };
}

export interface EntradaSerie {
  medicion_id: string;
  tomada_en: TiempoUtc;
  origen: Origen;
  demo_data: boolean;
  f0_hz: number | null;
  incertidumbre_hz: number | null;
  aceptada: boolean;
  motivo_rechazo: string | null;
  evento_id: string | null;
  caida_desde_inicio_pct: number | null;
  u_desde_inicio_pct: number | null;
  caida_desde_anterior_pct: number | null;
  u_desde_anterior_pct: number | null;
  estado: EstadoDeEntrada;
}

export interface ExtremoResumen {
  medicion_id: string;
  tomada_en: TiempoUtc;
  f0_hz: number;
  incertidumbre_hz: number;
}

export interface Resumen {
  primera: ExtremoResumen | null;
  ultima: ExtremoResumen | null;
  caida_total_pct: number | null;
  u_caida_total_pct: number | null;
  caida_total_hz: number | null;
  incertidumbre_caida_total_hz: number | null;
  aceptadas: number;
  rechazadas: number;
  eventos_en_medio: number;
  nota: string | null;
}

export interface Historial {
  edificio_id: string;
  desde: TiempoUtc | null;
  hasta: TiempoUtc | null;
  linea_base_id: string | null;
  demo_data: boolean;
  serie: EntradaSerie[];
  eventos: EventoSismico[];
  resumen: Resumen | null;
}

// --- Formas (docs/formas.md) ---

export interface Contorno {
  zona_id: string;
  tipo: "piso" | "referencia";
  piso: number | null;
  puntos_px: [number, number][];
  area_px2: number;
  centroide: { x_px: number; y_px: number };
  caja: Rectangulo;
  metodo: "grabcut" | "umbral" | "rectangulo" | "modelo";
}

export interface Trayectoria {
  zona_id: string;
  perdida: boolean;
  t_s: number[];
  x_px: number[];
  y_px: number[];
}

export interface Formas {
  medicion_id: string;
  edificio_id: string;
  demo_data: boolean;
  guardada_en: TiempoUtc;
  modelo: string;
  foto: { ancho_px: number; alto_px: number; tomada_en: TiempoUtc | null; disponible: boolean; url: string | null };
  contornos: Contorno[];
  trayectorias: Trayectoria[];
}

// --- Peticiones ---

async function leer<T>(ruta: string): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`/api${ruta}`);
  } catch {
    throw new ErrorApi(0, MENSAJE_SIN_CONEXION);
  }
  if (!respuesta.ok) {
    let detalle: unknown = null;
    try {
      detalle = ((await respuesta.json()) as { detail?: unknown }).detail ?? null;
    } catch {
      detalle = null;
    }
    const mensaje = typeof detalle === "string" && detalle.trim() !== "" ? detalle : `El servidor respondió con un error (${respuesta.status}).`;
    throw new ErrorApi(respuesta.status, mensaje);
  }
  try {
    return (await respuesta.json()) as T;
  } catch {
    throw new ErrorApi(respuesta.status, "El servidor respondió algo que no es JSON.");
  }
}

const id = encodeURIComponent;

/** Medianoche de hoy en la Ciudad de México (UTC−6, sin horario de verano), como tiempo con zona. */
export function inicioDeHoy(ahora: Date = new Date()): string {
  const dia = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City", year: "numeric", month: "2-digit", day: "2-digit" }).format(ahora);
  return `${dia}T00:00:00-06:00`;
}

/** GET /api/edificios/{id}/historial. `desde` limita la ventana (docs/historial.md). */
export function obtenerHistorial(edificioId: string, desde?: string): Promise<Historial> {
  return leer(`/edificios/${id(edificioId)}/historial${desde ? `?desde=${id(desde)}` : ""}`);
}

/** GET /api/edificios/{id}: de aquí salen el espectro y el veredicto de cámara de cada medición. */
export async function obtenerMediciones(edificioId: string): Promise<MedicionConCamara[]> {
  const detalle = await leer<{ mediciones?: MedicionConCamara[] }>(`/edificios/${id(edificioId)}`);
  return detalle.mediciones ?? [];
}

/** GET /api/mediciones/{id}/formas. null si la medición no tiene formas guardadas (404). */
export async function obtenerFormas(medicionId: string): Promise<Formas | null> {
  try {
    return await leer<Formas>(`/mediciones/${id(medicionId)}/formas`);
  } catch (error) {
    if (error instanceof ErrorApi && error.status === 404) return null;
    throw error;
  }
}

// --- Ganchos ---

export type Ventana = "hoy" | "todo";

export type DatosPulso =
  | { estado: "cargando"; historial: null; mediciones: null; error: null }
  | { estado: "error"; historial: null; mediciones: null; error: string }
  | { estado: "datos"; historial: Historial; mediciones: Map<string, MedicionConCamara>; error: null };

const CARGANDO: DatosPulso = { estado: "cargando", historial: null, mediciones: null, error: null };

/** Historial y mediciones de un edificio. Se vuelve a pedir cuando llega una medición suya por el stream. */
export function usePulso(edificioId: string, ventana: Ventana, marca: string | null): DatosPulso & { ventana: Ventana; recargar: () => void } {
  const [resultado, setResultado] = useState<{ clave: string; datos: DatosPulso }>({ clave: "", datos: CARGANDO });
  const [vuelta, setVuelta] = useState(0);
  const clave = `${edificioId}|${ventana}`;

  useEffect(() => {
    let vigente = true;
    Promise.all([obtenerHistorial(edificioId, ventana === "hoy" ? inicioDeHoy() : undefined), obtenerMediciones(edificioId)])
      .then(([historial, mediciones]) => {
        if (vigente) setResultado({ clave, datos: { estado: "datos", historial, mediciones: new Map(mediciones.map((m) => [m.id, m])), error: null } });
      })
      .catch((error: unknown) => {
        const mensaje = error instanceof Error ? error.message : "No se pudo leer el historial del edificio.";
        if (vigente) setResultado({ clave, datos: { estado: "error", historial: null, mediciones: null, error: mensaje } });
      });
    return () => {
      vigente = false;
    };
  }, [clave, edificioId, ventana, vuelta, marca]);

  useEffect(
    () =>
      alRecibir((nombre, datos) => {
        if (nombre === "evento") setVuelta((v) => v + 1);
        if (nombre === "medicion" && (datos as Medicion).edificio_id === edificioId) setVuelta((v) => v + 1);
      }),
    [edificioId],
  );

  const recargar = useCallback(() => setVuelta((v) => v + 1), []);
  // Al cambiar de edificio o de ventana no se muestran los datos del anterior.
  const datos = resultado.clave === clave ? resultado.datos : CARGANDO;
  return { ...datos, ventana, recargar };
}

/** Formas de una medición: undefined mientras carga, null si no tiene, o un mensaje de error. */
export type EstadoFormas = { formas: Formas | null | undefined; error: string | null };

export function useFormas(medicionId: string | null): EstadoFormas {
  const cache = useRef(new Map<string, Formas | null>());
  const [, setVuelta] = useState(0);
  const [errores, setErrores] = useState<Record<string, string>>({});

  useEffect(() => {
    if (medicionId === null || cache.current.has(medicionId)) return;
    let vigente = true;
    obtenerFormas(medicionId)
      .then((formas) => {
        cache.current.set(medicionId, formas);
        if (vigente) setVuelta((v) => v + 1);
      })
      .catch((error: unknown) => {
        const mensaje = error instanceof Error ? error.message : "No se pudieron leer las formas.";
        if (vigente) setErrores((e) => ({ ...e, [medicionId]: mensaje }));
      });
    return () => {
      vigente = false;
    };
  }, [medicionId]);

  if (medicionId === null) return { formas: null, error: null };
  if (errores[medicionId]) return { formas: null, error: errores[medicionId] };
  return { formas: cache.current.get(medicionId), error: null };
}
