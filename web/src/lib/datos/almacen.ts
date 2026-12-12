// Almacén en memoria de lo que se le pidió al servidor: una entrada por recurso.
// Los ganchos se suscriben a una entrada y el stream la actualiza; así todas las pantallas
// que leen el mismo recurso ven el mismo dato y solo se pide una vez.
import { ErrorApi } from "./cliente";

/** Los cuatro estados de un recurso. Lo no cargado es null, nunca un valor inventado. */
export type EstadoRecurso<T> =
  | { estado: "cargando"; datos: null; error: null }
  | { estado: "vacio"; datos: T | null; error: null }
  | { estado: "error"; datos: null; error: string }
  | { estado: "datos"; datos: T; error: null };

export const CARGANDO: EstadoRecurso<never> = { estado: "cargando", datos: null, error: null };

export interface Definicion<T> {
  cargar: () => Promise<T>;
  /** Dice si una respuesta correcta cuenta como «vacío» (lista sin elementos, null). */
  esVacio: (datos: T) => boolean;
  /** Códigos HTTP que significan «todavía no hay», no un fallo (por ejemplo 404 del informe). */
  vacioSi?: number[];
}

interface Entrada {
  definicion: Definicion<unknown>;
  valor: EstadoRecurso<unknown>;
  oyentes: Set<() => void>;
  /** Número de la petición más reciente: una respuesta vieja nunca pisa a una nueva. */
  turno: number;
}

const entradas = new Map<string, Entrada>();

function resuelto<T>(definicion: Definicion<T>, datos: T): EstadoRecurso<T> {
  return definicion.esVacio(datos)
    ? { estado: "vacio", datos, error: null }
    : { estado: "datos", datos, error: null };
}

function poner(entrada: Entrada, valor: EstadoRecurso<unknown>): void {
  entrada.valor = valor;
  for (const oyente of entrada.oyentes) oyente();
}

function pedir(entrada: Entrada): void {
  const turno = ++entrada.turno;
  entrada.definicion.cargar().then(
    (datos) => {
      if (entrada.turno === turno) poner(entrada, resuelto(entrada.definicion, datos));
    },
    (fallo: unknown) => {
      if (entrada.turno !== turno) return;
      if (fallo instanceof ErrorApi && entrada.definicion.vacioSi?.includes(fallo.status)) {
        poner(entrada, { estado: "vacio", datos: null, error: null });
        return;
      }
      const mensaje = fallo instanceof Error ? fallo.message : "Ocurrió un error inesperado.";
      poner(entrada, { estado: "error", datos: null, error: mensaje });
    },
  );
}

/** Suscribe a un recurso; la primera suscripción lo pide al servidor. Devuelve cómo salirse. */
export function suscribir<T>(clave: string, definicion: Definicion<T>, oyente: () => void): () => void {
  let entrada = entradas.get(clave);
  if (!entrada) {
    entrada = { definicion: definicion as Definicion<unknown>, valor: CARGANDO, oyentes: new Set(), turno: 0 };
    entradas.set(clave, entrada);
    pedir(entrada);
  }
  entrada.oyentes.add(oyente);
  const propia = entrada;
  return () => {
    propia.oyentes.delete(oyente);
  };
}

export function leer<T>(clave: string): EstadoRecurso<T> {
  return (entradas.get(clave)?.valor ?? CARGANDO) as EstadoRecurso<T>;
}

/**
 * Vuelve a pedir un recurso. Mientras llega la respuesta se sigue mostrando lo que había
 * (no parpadea a «cargando»), salvo que estuviera en error. Si nadie lo mira, se olvida
 * y se pedirá de nuevo cuando alguien lo necesite.
 */
export function recargar(clave: string): void {
  const entrada = entradas.get(clave);
  if (!entrada) return;
  if (entrada.oyentes.size === 0) {
    entrada.turno++;
    entradas.delete(clave);
    return;
  }
  if (entrada.valor.estado === "error") poner(entrada, CARGANDO);
  pedir(entrada);
}

/** Vuelve a pedir todos los recursos cuya clave empieza con `prefijo`. */
export function recargarPrefijo(prefijo: string): void {
  for (const clave of entradas.keys()) {
    if (clave.startsWith(prefijo)) recargar(clave);
  }
}

/** Cambia en el sitio los datos ya cargados de un recurso. No hace nada si aún no hay datos. */
export function modificar<T>(clave: string, cambio: (datos: T) => T): void {
  const entrada = entradas.get(clave);
  if (!entrada || entrada.valor.datos === null) return;
  const siguiente = cambio(entrada.valor.datos as T);
  if (siguiente === entrada.valor.datos) return;
  // Un dato que llegó por el stream es más nuevo que una petición en vuelo: esa respuesta se descarta.
  entrada.turno++;
  poner(entrada, resuelto(entrada.definicion, siguiente));
}

/** Fija el valor de un recurso que ya existe (por ejemplo el evento abierto que llegó por el stream). */
export function fijar<T>(clave: string, datos: T): void {
  const entrada = entradas.get(clave);
  if (!entrada) return;
  entrada.turno++;
  poner(entrada, resuelto(entrada.definicion, datos));
}

/** Olvida todo. Solo para pruebas. */
export function vaciarAlmacen(): void {
  for (const entrada of entradas.values()) entrada.turno++;
  entradas.clear();
}
