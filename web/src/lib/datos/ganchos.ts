// Ganchos de React sobre el cliente tipado. Cada uno expone los cuatro estados:
//   cargando · vacio · error · datos
// y se mantiene al día con los eventos de GET /api/stream (una sola conexión para toda la app).
import { useCallback, useEffect, useMemo, useSyncExternalStore } from "react";

import {
  CARGANDO,
  leer,
  recargar as recargarClave,
  suscribir,
  vaciarAlmacen,
  type Definicion,
  type EstadoRecurso,
} from "./almacen";
import {
  listarEdificios,
  obtenerEdificio,
  obtenerEventoAbierto,
  obtenerInforme,
  obtenerNodoEstado,
  obtenerPrioridad,
} from "./cliente";
import {
  cerrarStreamParaPruebas,
  CLAVES,
  conectarStream,
  leerConexion,
  leerProgreso,
  suscribirConexion,
  suscribirProgreso,
  type EstadoConexion,
} from "./stream";
import type {
  Edificio,
  EdificioDetalle,
  EventoSismico,
  Informe,
  NodoEstado,
  NodoProgreso,
  Prioridad,
} from "./tipos";

/**
 * Lo que devuelve cada gancho.
 *  - cargando: aún no hay respuesta.
 *  - vacio: el servidor respondió y no hay nada que mostrar (lista vacía, null, o falta el id).
 *  - error: `error` trae un mensaje en español listo para mostrarse.
 *  - datos: `datos` trae la respuesta.
 * `recargar()` vuelve a pedir el recurso.
 */
export type Recurso<T> = EstadoRecurso<T> & { recargar: () => void };

const VACIO: EstadoRecurso<never> = { estado: "vacio", datos: null, error: null };
const sinSuscripcion = () => () => {};

/** `clave` null significa que falta un dato para pedir (por ejemplo, no hay evento): vacío. */
function useRecurso<T>(clave: string | null, definicion: Definicion<T>): Recurso<T> {
  const suscripcion = useCallback(
    (oyente: () => void) => (clave === null ? sinSuscripcion() : suscribir(clave, definicion, oyente)),
    // La definición depende solo de la clave: no hace falta volver a suscribirse si cambia su identidad.
    [clave],
  );
  const valor = useSyncExternalStore(
    suscripcion,
    () => (clave === null ? (VACIO as EstadoRecurso<T>) : leer<T>(clave)),
    () => CARGANDO as EstadoRecurso<T>,
  );
  useEffect(() => {
    conectarStream();
  }, []);
  const recargar = useCallback(() => {
    if (clave !== null) recargarClave(clave);
  }, [clave]);
  return useMemo(() => ({ ...valor, recargar }), [valor, recargar]);
}

const listaVacia = (lista: unknown[]) => lista.length === 0;
const nunca = () => false;

/** GET /api/edificios, cada edificio con su estado. Vacío: no hay edificios. */
export function useEdificios(): Recurso<Edificio[]> {
  return useRecurso(CLAVES.edificios, { cargar: () => listarEdificios(), esVacio: listaVacia });
}

/** GET /api/edificios/{id} con su historial. Vacío: `id` es null. Un id que no existe es error (404). */
export function useEdificio(id: string | null): Recurso<EdificioDetalle> {
  return useRecurso(id === null ? null : CLAVES.edificio(id), {
    cargar: () => obtenerEdificio(id ?? ""),
    esVacio: nunca,
  });
}

/** GET /api/eventos/abierto. Vacío: no hay evento abierto (el servidor responde 200 con null). */
export function useEventoAbierto(): Recurso<EventoSismico> {
  return useRecurso<EventoSismico | null>(CLAVES.eventoAbierto, {
    cargar: obtenerEventoAbierto,
    esVacio: (evento) => evento === null,
  }) as Recurso<EventoSismico>;
}

/**
 * GET /api/eventos/{id}/prioridad. Vacío: `eventoId` es null, o no hay rojos ni amarillos
 * ni edificios sin medir (en ese caso `datos` trae las dos listas vacías).
 */
export function usePrioridad(eventoId: string | null): Recurso<Prioridad> {
  return useRecurso(eventoId === null ? null : CLAVES.prioridad(eventoId), {
    cargar: () => obtenerPrioridad(eventoId ?? ""),
    esVacio: (p) => p.orden.length === 0 && p.sin_medir.length === 0,
  });
}

/**
 * GET /api/eventos/{id}/informe. Vacío: `eventoId` es null o todavía no se ha generado ninguno
 * (404). Tras generar uno con `generarInforme`, llama `recargar()`.
 */
export function useInforme(eventoId: string | null): Recurso<Informe> {
  return useRecurso(eventoId === null ? null : CLAVES.informe(eventoId), {
    cargar: () => obtenerInforme(eventoId ?? ""),
    esVacio: nunca,
    vacioSi: [404],
  });
}

/**
 * GET /api/nodo/estado más el avance en vivo de la medición (`progreso`, del evento
 * `nodo_progreso`; null si no se está midiendo). Vacío: el nodo local está apagado (404).
 */
export function useNodo(): Recurso<NodoEstado> & { progreso: NodoProgreso | null } {
  const recurso = useRecurso(CLAVES.nodo, { cargar: obtenerNodoEstado, esVacio: nunca, vacioSi: [404] });
  const progreso = useSyncExternalStore(suscribirProgreso, leerProgreso, () => null);
  return useMemo(() => ({ ...recurso, progreso }), [recurso, progreso]);
}

/**
 * Abre GET /api/stream (una sola vez para toda la app, lo llame quien lo llame) y dice cómo
 * va la conexión: «conectando», «abierto» o «reconectando». Se reconecta sola.
 */
export function useStream(): EstadoConexion {
  useEffect(() => {
    conectarStream();
  }, []);
  return useSyncExternalStore(suscribirConexion, leerConexion, () => "conectando" as const);
}

/** Olvida datos y conexión. Solo para pruebas (en afterEach). */
export function reiniciarDatosParaPruebas(): void {
  cerrarStreamParaPruebas();
  vaciarAlmacen();
}
