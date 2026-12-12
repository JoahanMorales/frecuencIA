// Una función por ruta de docs/CONTRATO.md. Todas pasan por /api (misma puerta que lib/api.ts),
// pero aquí se lee el cuerpo del error: el contrato responde {"detail": "..."} con un mensaje
// en español listo para mostrarse, y la interfaz lo necesita.
import type {
  CuerpoError,
  Edificio,
  EdificioDetalle,
  EdificioNuevo,
  EventoSismico,
  Informe,
  Medicion,
  MedicionEntrada,
  NodoEstado,
  NodoMedir,
  NodoMedirRespuesta,
  Prioridad,
  Referencia,
  ReferenciaComparada,
  ReferenciaNueva,
  Zonas,
} from "./tipos";

export const MENSAJE_SIN_CONEXION = "No se pudo conectar con el servidor de Pulso Urbano.";

/** Error de una petición. `status` es 0 cuando no hubo respuesta (sin red o servidor apagado). */
export class ErrorApi extends Error {
  readonly status: number;
  readonly detalle: CuerpoError["detail"] | null;

  constructor(status: number, mensaje: string, detalle: CuerpoError["detail"] | null = null) {
    super(mensaje);
    this.name = "ErrorApi";
    this.status = status;
    this.detalle = detalle;
  }
}

function mensajeDe(status: number, detalle: CuerpoError["detail"] | null): string {
  if (typeof detalle === "string" && detalle.trim() !== "") return detalle;
  if (Array.isArray(detalle) && detalle.length > 0) {
    const campos = detalle.map((e) => `${e.loc.slice(1).join(".")}: ${e.msg}`).join("; ");
    return `Los datos enviados no cumplen el contrato (${campos}).`;
  }
  return `El servidor respondió con un error (${status}).`;
}

async function pedir<T>(metodo: string, ruta: string, cuerpo?: unknown): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`/api${ruta}`, {
      method: metodo,
      headers: cuerpo === undefined ? undefined : { "Content-Type": "application/json" },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch {
    throw new ErrorApi(0, MENSAJE_SIN_CONEXION);
  }
  if (!respuesta.ok) {
    let detalle: CuerpoError["detail"] | null = null;
    try {
      detalle = ((await respuesta.json()) as Partial<CuerpoError>).detail ?? null;
    } catch {
      detalle = null;
    }
    throw new ErrorApi(respuesta.status, mensajeDe(respuesta.status, detalle), detalle);
  }
  try {
    return (await respuesta.json()) as T;
  } catch {
    throw new ErrorApi(respuesta.status, "El servidor respondió algo que no es JSON.");
  }
}

const id = encodeURIComponent;

// --- Edificios ---

/** GET /api/edificios. `demoData` filtra por los del simulacro (true) o los que no lo son (false). */
export function listarEdificios(demoData?: boolean): Promise<Edificio[]> {
  return pedir("GET", demoData === undefined ? "/edificios" : `/edificios?demo_data=${demoData}`);
}

/** POST /api/edificios → 201 con el edificio en gris «Sin línea base». */
export function crearEdificio(nuevo: EdificioNuevo): Promise<Edificio> {
  return pedir("POST", "/edificios", nuevo);
}

/** GET /api/edificios/{id}: el edificio con su historial de mediciones. 404 si no existe. */
export function obtenerEdificio(edificioId: string): Promise<EdificioDetalle> {
  return pedir("GET", `/edificios/${id(edificioId)}`);
}

/** POST /api/edificios/{id}/linea-base. 409 si la medición no es aceptada o es de otro edificio. */
export function fijarLineaBase(edificioId: string, medicionId: string): Promise<Edificio> {
  return pedir("POST", `/edificios/${id(edificioId)}/linea-base`, { medicion_id: medicionId });
}

/** GET /api/edificios/{id}/referencias, de la más reciente a la más antigua. */
export function listarReferencias(edificioId: string): Promise<ReferenciaComparada[]> {
  return pedir("GET", `/edificios/${id(edificioId)}/referencias`);
}

/** POST /api/edificios/{id}/referencias con exactamente uno de f0_hz o csv_texto. */
export function crearReferencia(edificioId: string, nueva: ReferenciaNueva): Promise<Referencia> {
  return pedir("POST", `/edificios/${id(edificioId)}/referencias`, nueva);
}

// --- Mediciones ---

/** POST /api/mediciones. El servidor asigna id y evento_id. */
export function enviarMedicion(medicion: MedicionEntrada): Promise<Medicion> {
  return pedir("POST", "/mediciones", medicion);
}

// --- Eventos sísmicos ---

/** GET /api/eventos, del más reciente al más antiguo. */
export function listarEventos(): Promise<EventoSismico[]> {
  return pedir("GET", "/eventos");
}

/** POST /api/eventos. 409 si ya hay uno abierto. */
export function abrirEvento(nombre: string): Promise<EventoSismico> {
  return pedir("POST", "/eventos", { nombre });
}

/** GET /api/eventos/abierto: 200 con el evento, o 200 con null si no hay ninguno. */
export function obtenerEventoAbierto(): Promise<EventoSismico | null> {
  return pedir("GET", "/eventos/abierto");
}

/** POST /api/eventos/{id}/cerrar. 409 si ya estaba cerrado. */
export function cerrarEvento(eventoId: string): Promise<EventoSismico> {
  return pedir("POST", `/eventos/${id(eventoId)}/cerrar`);
}

/** GET /api/eventos/{id}/prioridad: orden de inspección y edificios sin medir. */
export function obtenerPrioridad(eventoId: string): Promise<Prioridad> {
  return pedir("GET", `/eventos/${id(eventoId)}/prioridad`);
}

/** GET /api/eventos/{id}/informe. 404 si el evento no existe o no se ha generado ninguno. */
export function obtenerInforme(eventoId: string): Promise<Informe> {
  return pedir("GET", `/eventos/${id(eventoId)}/informe`);
}

/** POST /api/eventos/{id}/informe → 201 con el informe generado. */
export function generarInforme(eventoId: string): Promise<Informe> {
  return pedir("POST", `/eventos/${id(eventoId)}/informe`);
}

// --- Nodo local (404 con NODO_LOCAL=off) ---

/** GET /api/nodo/estado. */
export function obtenerNodoEstado(): Promise<NodoEstado> {
  return pedir("GET", "/nodo/estado");
}

/**
 * GET /api/nodo/cuadro.jpg: no es JSON, se usa como `src` de una imagen.
 * `marca` cambia la dirección para pedir un cuadro nuevo.
 */
export function urlCuadroNodo(marca?: number | string): string {
  return marca === undefined ? "/api/nodo/cuadro.jpg" : `/api/nodo/cuadro.jpg?t=${id(String(marca))}`;
}

/** PUT /api/nodo/zonas. 422 sin al menos un piso y tres referencias. */
export function guardarZonas(zonas: Zonas): Promise<Zonas> {
  return pedir("PUT", "/nodo/zonas", zonas);
}

/** POST /api/nodo/medir → 202. 409 si ya hay una medición en curso o no hay zonas. */
export function medirConNodo(orden: NodoMedir): Promise<NodoMedirRespuesta> {
  return pedir("POST", "/nodo/medir", orden);
}

/** GET /api/stream: se abre con useStream(), no con fetch. */
export const RUTA_STREAM = "/api/stream";

// --- Simulacro de ciudad (docs/CONTRATO.md §5; el contrato no fija la forma de su respuesta) ---

export function encenderSimulacro(): Promise<unknown> {
  return pedir("POST", "/simulacro/encender");
}

export function apagarSimulacro(): Promise<unknown> {
  return pedir("POST", "/simulacro/apagar");
}
