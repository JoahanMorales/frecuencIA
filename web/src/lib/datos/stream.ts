// Tiempo real: una sola conexión a GET /api/stream para toda la app.
// Reglas de docs/CONTRATO.md §3 y §4:
//  - `estado`: se pone en el edificio con ese edificio_id; si no se conoce, se pide la lista.
//  - `medicion`: se agrega al historial del edificio.
//  - `evento`: se abrió o cerró un sismo; se vuelve a pedir GET /api/edificios.
//  - `nodo_progreso`: avance de la medición del nodo local; no se guarda.
//  - Tras reconectar se vuelven a pedir GET /api/edificios y GET /api/eventos/abierto,
//    porque los mensajes perdidos durante el corte no se reenvían.
import { fijar, leer, modificar, recargar, recargarPrefijo } from "./almacen";
import { RUTA_STREAM } from "./cliente";
import type {
  Edificio,
  EdificioDetalle,
  Estado,
  EventoSismico,
  EventosStream,
  Medicion,
  NodoEstado,
  NodoProgreso,
  NombreEventoStream,
} from "./tipos";

export const CLAVES = {
  edificios: "edificios",
  edificio: (id: string) => `edificio:${id}`,
  eventoAbierto: "evento-abierto",
  prioridad: (eventoId: string) => `prioridad:${eventoId}`,
  informe: (eventoId: string) => `informe:${eventoId}`,
  nodo: "nodo",
} as const;

export type EstadoConexion = "conectando" | "abierto" | "reconectando";

const ESPERA_MINIMA_MS = 1000;
const ESPERA_MAXIMA_MS = 15000;

let fuente: EventSource | null = null;
let conexion: EstadoConexion = "conectando";
let huboCorte = false;
let espera = ESPERA_MINIMA_MS;
let temporizador: ReturnType<typeof setTimeout> | null = null;
let progreso: NodoProgreso | null = null;

const oyentesConexion = new Set<() => void>();
const oyentesProgreso = new Set<() => void>();
const oyentesEventos = new Set<(nombre: NombreEventoStream, datos: unknown) => void>();

function avisar(oyentes: Set<() => void>): void {
  for (const oyente of oyentes) oyente();
}

function ponerConexion(nueva: EstadoConexion): void {
  if (conexion === nueva) return;
  conexion = nueva;
  avisar(oyentesConexion);
}

function ponerProgreso(nuevo: NodoProgreso | null): void {
  if (progreso === nuevo) return;
  progreso = nuevo;
  avisar(oyentesProgreso);
}

// --- Qué hace cada evento con los datos ya cargados ---

function alLlegarEstado(estado: Estado): void {
  const lista = leer<Edificio[]>(CLAVES.edificios);
  if (lista.datos && !lista.datos.some((e) => e.id === estado.edificio_id)) {
    recargar(CLAVES.edificios);
  } else {
    modificar<Edificio[]>(CLAVES.edificios, (edificios) =>
      edificios.map((e) => (e.id === estado.edificio_id ? { ...e, estado } : e)),
    );
  }
  modificar<EdificioDetalle>(CLAVES.edificio(estado.edificio_id), (e) => ({
    ...e,
    estado,
    // Una línea base recién fijada llega aquí como calculado_con.linea_base_id.
    linea_base_id: estado.calculado_con.linea_base_id ?? e.linea_base_id,
  }));
  // El orden de inspección sale de los estados: se vuelve a pedir al servidor, no se calcula aquí.
  recargarPrefijo("prioridad:");
}

function alLlegarMedicion(medicion: Medicion): void {
  modificar<EdificioDetalle>(CLAVES.edificio(medicion.edificio_id), (e) =>
    e.mediciones.some((m) => m.id === medicion.id) ? e : { ...e, mediciones: [...e.mediciones, medicion] },
  );
  const nodo = leer<NodoEstado>(CLAVES.nodo).datos;
  if (!nodo || nodo.edificio_id === null || nodo.edificio_id === medicion.edificio_id) {
    // La medición del nodo local terminó: ya no hay avance que mostrar y su estado cambió.
    ponerProgreso(null);
    recargar(CLAVES.nodo);
  }
}

function alLlegarEvento(evento: EventoSismico): void {
  fijar<EventoSismico | null>(CLAVES.eventoAbierto, evento.cerrado_en === null ? evento : null);
  recargar(CLAVES.edificios);
  recargarPrefijo("edificio:");
  recargarPrefijo("prioridad:");
}

function alReconectar(): void {
  recargar(CLAVES.edificios);
  recargar(CLAVES.eventoAbierto);
  recargarPrefijo("edificio:");
  recargarPrefijo("prioridad:");
  recargar(CLAVES.nodo);
}

const manejadores: { [N in NombreEventoStream]: (datos: EventosStream[N]) => void } = {
  estado: alLlegarEstado,
  medicion: alLlegarMedicion,
  evento: alLlegarEvento,
  nodo_progreso: ponerProgreso,
};

function recibir<N extends NombreEventoStream>(nombre: N, mensaje: MessageEvent): void {
  let datos: EventosStream[N];
  try {
    datos = JSON.parse(String(mensaje.data)) as EventosStream[N];
  } catch {
    return; // Un mensaje que no es JSON se ignora; el siguiente estado lo corrige.
  }
  manejadores[nombre](datos);
  for (const oyente of oyentesEventos) oyente(nombre, datos);
}

// --- Conexión ---

function abrir(): void {
  const nueva = new EventSource(RUTA_STREAM);
  fuente = nueva;
  nueva.onopen = () => {
    espera = ESPERA_MINIMA_MS;
    ponerConexion("abierto");
    if (huboCorte) {
      huboCorte = false;
      alReconectar();
    }
  };
  nueva.onerror = () => {
    huboCorte = true;
    ponerConexion("reconectando");
    // En CONNECTING el navegador reintenta solo (y manda Last-Event-ID). En CLOSED ya se rindió
    // (por ejemplo, el servidor respondió con error): se abre una conexión nueva tras una espera.
    if (nueva.readyState === EventSource.CLOSED && fuente === nueva && temporizador === null) {
      temporizador = setTimeout(() => {
        temporizador = null;
        if (fuente === nueva) abrir();
      }, espera);
      espera = Math.min(espera * 2, ESPERA_MAXIMA_MS);
    }
  };
  for (const nombre of Object.keys(manejadores) as NombreEventoStream[]) {
    nueva.addEventListener(nombre, (mensaje) => recibir(nombre, mensaje as MessageEvent));
  }
}

/**
 * Abre el stream si aún no está abierto. Llamarlo muchas veces no abre más conexiones:
 * la conexión es una sola y vive mientras viva la app. Sin EventSource (pruebas sin doble,
 * render en servidor) no hace nada.
 */
export function conectarStream(): void {
  if (fuente !== null || typeof EventSource === "undefined") return;
  abrir();
}

export function leerConexion(): EstadoConexion {
  return conexion;
}

export function suscribirConexion(oyente: () => void): () => void {
  oyentesConexion.add(oyente);
  return () => {
    oyentesConexion.delete(oyente);
  };
}

export function leerProgreso(): NodoProgreso | null {
  return progreso;
}

export function suscribirProgreso(oyente: () => void): () => void {
  oyentesProgreso.add(oyente);
  return () => {
    oyentesProgreso.delete(oyente);
  };
}

/** Para quien necesite cada evento tal cual llega (por ejemplo, animar la última medición). */
export function alRecibir(oyente: (nombre: NombreEventoStream, datos: unknown) => void): () => void {
  oyentesEventos.add(oyente);
  return () => {
    oyentesEventos.delete(oyente);
  };
}

/** Cierra la conexión y olvida su estado. Solo para pruebas. */
export function cerrarStreamParaPruebas(): void {
  if (temporizador !== null) clearTimeout(temporizador);
  temporizador = null;
  fuente?.close();
  fuente = null;
  conexion = "conectando";
  huboCorte = false;
  espera = ESPERA_MINIMA_MS;
  progreso = null;
  oyentesConexion.clear();
  oyentesProgreso.clear();
  oyentesEventos.clear();
}
