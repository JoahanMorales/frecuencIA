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

/** La línea base y la medición con la que el semáforo calculó el estado (`estado.calculado_con.medicion_id`). */
export function elegirComparacion(mediciones: Medicion[], lineaBaseId: string | null, actualId: string | null): Comparacion {
  const base = mediciones.find((m) => m.id === lineaBaseId && m.aceptada) ?? null;
  const actual = mediciones.find((m) => m.id === actualId && m.aceptada) ?? null;
  return { base, actual };
}

/** Interpolación cúbica monótona (Fritsch–Carlson): suaviza el trazo sin inventar picos ni valores negativos. */
export function suavizar(pares: [number, number][], paso = 0.02): [number, number][] {
  const n = pares.length;
  if (n < 3) return pares;
  const h: number[] = [];
  const d: number[] = [];
  for (let i = 0; i < n - 1; i++) {
    h.push(pares[i + 1][0] - pares[i][0]);
    d.push((pares[i + 1][1] - pares[i][1]) / h[i]);
  }
  const m: number[] = Array.from({ length: n }, () => 0);
  m[0] = d[0];
  m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) {
      m[i] = 0;
      m[i + 1] = 0;
      continue;
    }
    const a = m[i] / d[i];
    const b = m[i + 1] / d[i];
    const r = a * a + b * b;
    if (r > 9) {
      const t = 3 / Math.sqrt(r);
      m[i] = t * a * d[i];
      m[i + 1] = t * b * d[i];
    }
  }
  const salida: [number, number][] = [];
  for (let i = 0; i < n - 1; i++) {
    const pasos = Math.max(1, Math.round(h[i] / paso));
    for (let k = 0; k < pasos; k++) {
      const t = k / pasos;
      const t2 = t * t;
      const t3 = t2 * t;
      const y =
        (2 * t3 - 3 * t2 + 1) * pares[i][1] +
        (t3 - 2 * t2 + t) * h[i] * m[i] +
        (-2 * t3 + 3 * t2) * pares[i + 1][1] +
        (t3 - t2) * h[i] * m[i + 1];
      salida.push([pares[i][0] + t * h[i], y]);
    }
  }
  salida.push(pares[n - 1]);
  return salida;
}

/** Pares [Hz, potencia] dentro de la banda que dibuja la gráfica, o null si no hay espectro. */
export function curvaCompensada(m: Medicion | null, fMax: number): [number, number][] | null {
  const e = m?.espectro;
  if (!e || e.frecuencias_hz.length === 0) return null;
  const pares: [number, number][] = [];
  e.frecuencias_hz.forEach((f, i) => {
    if (f >= 0.5 && f <= fMax) pares.push([f, e.compensada[i]]);
  });
  return pares.length > 1 ? suavizar(pares) : null;
}

/** Origen para el texto de ayuda de un número: incluye la fecha salvo que el origen ya la diga. */
export function origenConFecha(m: Medicion): string {
  const origen = textoOrigen(m.origen, m.tomada_en);
  return m.origen === "archivo" ? origen : `${origen}, ${fechaLegible(m.tomada_en)}`;
}
