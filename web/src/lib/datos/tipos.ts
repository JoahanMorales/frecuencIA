// Tipos del contrato de datos. Reflejan docs/CONTRATO.md campo por campo.
// Convenciones: unidades en el nombre (_hz, _s, _ms, _px, _pct), tiempos ISO 8601 UTC,
// y lo no medido es null, nunca 0: la interfaz lo muestra como «no medido».

export type TipoUso = "hospital" | "escuela" | "vivienda" | "otro";
export type Origen = "camara" | "archivo" | "sintetico";
export type Color = "gris" | "verde" | "amarillo" | "rojo";
export type Redaccion = "claude" | "plantilla";
export type FuenteNodo = "camara" | "archivo";

/** Tiempo ISO 8601 en UTC con sufijo Z, por ejemplo 2026-12-12T08:00:00Z. */
export type TiempoUtc = string;

// --- Estado (derivado, nunca se guarda) ---

export type TextoEstado =
  | "Sin línea base"
  | "Pendiente de medir tras el sismo"
  | "Medición no concluyente"
  | "Revisar primero"
  | "Revisar pronto"
  | "Sin cambio medible";

export interface CalculadoCon {
  linea_base_id: string | null;
  medicion_id: string | null;
}

export interface Estado {
  edificio_id: string;
  color: Color;
  /** null sin línea base o sin medición posterior. Negativa si la frecuencia subió. */
  caida_pct: number | null;
  u_pct: number | null;
  texto: TextoEstado;
  nota: string | null;
  /** 1 = primero. null en gris y verde. */
  prioridad: number | null;
  calculado_con: CalculadoCon;
}

// --- Edificio ---

export interface EdificioNuevo {
  nombre: string;
  tipo_uso: TipoUso;
  pisos: number;
  lat: number;
  lon: number;
  es_maqueta?: boolean;
  demo_data?: boolean;
}

export interface Edificio {
  id: string;
  nombre: string;
  tipo_uso: TipoUso;
  pisos: number;
  lat: number;
  lon: number;
  es_maqueta: boolean;
  demo_data: boolean;
  linea_base_id: string | null;
  estado: Estado;
}

/** GET /api/edificios/{id}: el edificio con su historial, de la más antigua a la más reciente. */
export interface EdificioDetalle extends Edificio {
  mediciones: Medicion[];
}

export interface LineaBaseEntrada {
  medicion_id: string;
}

// --- Medicion ---

export interface MedicionPiso {
  piso: number;
  f_hz: number | null;
  amplitud_px: number | null;
}

/** Las tres listas tienen el mismo largo. */
export interface Espectro {
  frecuencias_hz: number[];
  cruda: number[];
  compensada: number[];
}

/** Cuerpo de POST /api/mediciones: una Medicion sin id ni evento_id. */
export interface MedicionEntrada {
  edificio_id: string;
  tomada_en: TiempoUtc;
  origen: Origen;
  /** Obligatoriamente true si origen es sintetico. */
  demo_data: boolean;
  fps_real: number;
  jitter_ms: number;
  duracion_s: number;
  golpes_validos: number;
  /** Mediana entre golpes. Obligatoria si aceptada. */
  f0_hz: number | null;
  /** 1 sigma entre golpes. Obligatoria si aceptada. */
  incertidumbre_hz: number | null;
  /** De 0 a 1. */
  calidad: number | null;
  aceptada: boolean;
  /** En español. Obligatorio si aceptada es false. */
  motivo_rechazo: string | null;
  f0_cruda_hz: number | null;
  por_piso: MedicionPiso[];
  espectro: Espectro | null;
}

export interface Medicion extends MedicionEntrada {
  id: string;
  /** Lo asigna el servidor: el evento abierto al recibirla. */
  evento_id: string | null;
}

// --- Zonas (pixeles del cuadro de GET /api/nodo/cuadro.jpg) ---

export interface Rectangulo {
  x: number;
  y: number;
  ancho: number;
  alto: number;
}

export interface ZonaPiso extends Rectangulo {
  /** Número de piso, 1 = el más bajo. */
  n: number;
}

export interface Zonas {
  /** Al menos 1. */
  pisos: ZonaPiso[];
  /** Al menos 3; zonas que no deben moverse. */
  referencias: Rectangulo[];
}

// --- EventoSismico ---

export interface EventoNuevo {
  nombre: string;
}

export interface EventoSismico {
  id: string;
  nombre: string;
  iniciado_en: TiempoUtc;
  /** null mientras está abierto. */
  cerrado_en: TiempoUtc | null;
}

// --- Prioridad e Informe ---

export interface RenglonPrioridad {
  prioridad: number;
  edificio_id: string;
  nombre: string;
  tipo_uso: TipoUso;
  demo_data: boolean;
  color: "rojo" | "amarillo";
  texto: TextoEstado;
  caida_pct: number;
  u_pct: number;
  f_base_hz: number;
  incertidumbre_base_hz: number;
  f_actual_hz: number;
  incertidumbre_actual_hz: number;
}

export interface SinMedir {
  edificio_id: string;
  nombre: string;
  tipo_uso: TipoUso;
  demo_data: boolean;
}

export interface Prioridad {
  evento_id: string;
  /** Solo rojos y amarillos. */
  orden: RenglonPrioridad[];
  /** Edificios sin medición aceptada dentro del evento. */
  sin_medir: SinMedir[];
}

export interface RenglonInforme extends RenglonPrioridad {
  /** La razón en lenguaje llano. */
  porque: string;
}

export interface Informe {
  evento_id: string;
  generado_en: TiempoUtc;
  redaccion: Redaccion;
  demo_data: boolean;
  orden: RenglonInforme[];
  texto: string;
  aviso_tamizaje: string;
}

// --- Referencia ---

export interface ReferenciaNueva {
  instrumento: string;
  /** Exactamente uno de f0_hz o csv_texto. */
  f0_hz?: number | null;
  csv_texto?: string | null;
  tomada_en?: TiempoUtc | null;
  medicion_id?: string | null;
}

export interface Referencia {
  id: string;
  edificio_id: string;
  instrumento: string;
  f0_hz: number;
  tomada_en: TiempoUtc;
  medicion_id: string | null;
}

/** Al leer: sin medición por cámara a menos de 10 minutos, los tres son null («no medido»). */
export interface ReferenciaComparada extends Referencia {
  f0_camara_hz: number | null;
  diferencia_hz: number | null;
  diferencia_pct: number | null;
}

// --- Nodo local (solo con NODO_LOCAL=on) ---

export interface NodoEstado {
  camara_disponible: boolean;
  fuente: FuenteNodo;
  grabada_en: TiempoUtc | null;
  ancho_px: number | null;
  alto_px: number | null;
  fps_real: number | null;
  fps_suficiente: boolean | null;
  luz_suficiente: boolean | null;
  zonas: Zonas | null;
  midiendo: boolean;
  edificio_id: string | null;
  avisos: string[];
  ultimo_error: string | null;
}

export interface NodoMedir {
  edificio_id: string;
  duracion_s?: number;
  como_linea_base?: boolean;
}

export interface NodoMedirRespuesta {
  edificio_id: string;
  duracion_s: number;
  como_linea_base: boolean;
  midiendo: boolean;
  iniciada_en: TiempoUtc;
}

// --- Eventos de GET /api/stream ---

export interface NodoProgreso {
  t_s: number;
  /** Desplazamiento horizontal de cada piso, el piso 1 primero. */
  por_piso_px: number[];
  cruda_px: number;
  golpes_detectados: number;
  restante_s: number;
}

export interface EventosStream {
  medicion: Medicion;
  estado: Estado;
  evento: EventoSismico;
  nodo_progreso: NodoProgreso;
}

export type NombreEventoStream = keyof EventosStream;

// --- Errores: todo error responde JSON con detail ---

export interface ErrorValidacion {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface CuerpoError {
  /** Mensaje en español en 404 y 409; lista de errores de validación en 422. */
  detail: string | ErrorValidacion[];
}
