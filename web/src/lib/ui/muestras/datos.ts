// Datos de EJEMPLO para las pantallas bloqueadas del design lock. Son el caso sintético de las pruebas
// (IDEA.md §4: 4.2 y 3.4 Hz son ejemplos de formato), nunca resultados. Cada pantalla de muestra lo rotula.
import type { ColorEstado } from "../estado";

export const ROTULO_MUESTRA = "Muestra de diseño · datos de ejemplo";

export type EdificioMuestra = {
  id: string;
  nombre: string;
  tipo: "hospital" | "escuela" | "vivienda" | "otro";
  lat: number;
  lon: number;
  color: ColorEstado;
  texto?: string;
  caida_pct: number | null;
  simulado: boolean;
};

export const EDIFICIOS_MUESTRA: EdificioMuestra[] = [
  { id: "torre-a", nombre: "Torre A · maqueta", tipo: "otro", lat: 19.4326, lon: -99.1332, color: "rojo", caida_pct: 19.0, simulado: false },
  { id: "torre-b", nombre: "Torre B · maqueta", tipo: "otro", lat: 19.4185, lon: -99.1135, color: "gris", texto: "Pendiente de medir tras el sismo", caida_pct: null, simulado: false },
  { id: "sim-07", nombre: "Edificio simulado 07", tipo: "vivienda", lat: 19.39, lon: -99.17, color: "amarillo", caida_pct: 8.1, simulado: true },
  { id: "sim-12", nombre: "Edificio simulado 12", tipo: "escuela", lat: 19.36, lon: -99.11, color: "amarillo", caida_pct: 6.4, simulado: true },
  { id: "sim-03", nombre: "Edificio simulado 03", tipo: "vivienda", lat: 19.47, lon: -99.12, color: "verde", caida_pct: 1.2, simulado: true },
  { id: "sim-21", nombre: "Edificio simulado 21", tipo: "otro", lat: 19.33, lon: -99.2, color: "verde", caida_pct: 0.4, simulado: true },
  { id: "sim-15", nombre: "Edificio simulado 15", tipo: "vivienda", lat: 19.42, lon: -99.07, color: "verde", caida_pct: 2.0, simulado: true },
  { id: "sim-30", nombre: "Edificio simulado 30", tipo: "otro", lat: 19.29, lon: -99.1, color: "gris", texto: "Pendiente de medir tras el sismo", caida_pct: null, simulado: true },
];

/** Espectro de ejemplo: picos de Lorentz en f (Hz). Solo para dibujar la forma en la muestra. */
export function espectroEjemplo(picos: { f: number; a: number; ancho: number }[], n = 200, fMax = 12): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const f = 0.5 + ((fMax - 0.5) * i) / n;
    let y = 0.03;
    for (const p of picos) y += p.a / (1 + ((f - p.f) / p.ancho) ** 2);
    out.push([f, y]);
  }
  return out;
}
