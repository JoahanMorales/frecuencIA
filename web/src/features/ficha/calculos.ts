import type { Medicion, Origen } from "../../lib/datos";

/** Números con punto decimal y dos decimales, como en el resto del producto («4.20 ± 0.05 Hz»). */
export function hz(valor: number): string {
  return valor.toFixed(2);
}

/** «4.20 ± 0.05» o null si la medición no trae frecuencia (se muestra «no medido», nunca 0). */
export function frecuenciaConIncertidumbre(m: Medicion | null): string | null {
  if (!m || m.f0_hz === null || m.incertidumbre_hz === null) return null;
  return `${hz(m.f0_hz)} ± ${hz(m.incertidumbre_hz)}`;
}

const FECHA = new Intl.DateTimeFormat("es-MX", {
  timeZone: "America/Mexico_City",
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function fechaLegible(iso: string): string {
  const fecha = new Date(iso);
  return Number.isNaN(fecha.getTime()) ? iso : FECHA.format(fecha).replace(".", "");
}

/** De dónde salió la medición, dicho como lo lee una persona. */
export function textoOrigen(origen: Origen, tomadaEn: string): string {
  if (origen === "camara") return "cámara en vivo";
  if (origen === "archivo") return `medición grabada el ${fechaLegible(tomadaEn)}`;
  return "sintética";
}

export interface Comparacion {
  base: Medicion | null;
  actual: Medicion | null;
}

/** La línea base y la última medición aceptada (la que manda el semáforo). */
export function elegirComparacion(mediciones: Medicion[], lineaBaseId: string | null): Comparacion {
  const base = mediciones.find((m) => m.id === lineaBaseId && m.aceptada) ?? null;
  const aceptadas = mediciones.filter((m) => m.aceptada);
  return { base, actual: aceptadas.length ? aceptadas[aceptadas.length - 1] : null };
}

/** Pares [Hz, potencia] dentro de la banda que dibuja la gráfica, o null si no hay espectro. */
export function curvaCompensada(m: Medicion | null, fMax: number): [number, number][] | null {
  const e = m?.espectro;
  if (!e || e.frecuencias_hz.length === 0) return null;
  const pares: [number, number][] = [];
  e.frecuencias_hz.forEach((f, i) => {
    if (f >= 0.5 && f <= fMax) pares.push([f, e.compensada[i]]);
  });
  return pares.length > 1 ? pares : null;
}

/** Origen para el texto de ayuda de un número: incluye la fecha salvo que el origen ya la diga. */
export function origenConFecha(m: Medicion): string {
  const origen = textoOrigen(m.origen, m.tomada_en);
  return m.origen === "archivo" ? origen : `${origen}, ${fechaLegible(m.tomada_en)}`;
}
