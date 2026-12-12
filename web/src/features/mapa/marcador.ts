import type { Edificio } from "../../lib/datos";
import type { ColorEstado } from "../../lib/ui";

// Lo que dice y cómo se dibuja cada edificio en el mapa (igual en el contorno local y en Leaflet).
export type Marcador = {
  id: string;
  lat: number;
  lon: number;
  color: ColorEstado;
  nombre: string;
  simulado: boolean;
  etiqueta: string;
  destacado: boolean;
};

export function aMarcador(e: Edificio): Marcador {
  const simulado = e.demo_data;
  return {
    id: e.id,
    lat: e.lat,
    lon: e.lon,
    color: e.estado.color,
    nombre: e.nombre,
    simulado,
    etiqueta: `${e.nombre}${simulado ? " · simulado" : ""} · ${e.estado.texto}`,
    destacado: e.es_maqueta,
  };
}

/** Se dibujan primero los grises y al final los rojos, para que un rojo nunca quede tapado. */
const ORDEN: Record<ColorEstado, number> = { gris: 0, verde: 1, amarillo: 2, rojo: 3 };
export function ordenDeDibujo(a: Marcador, b: Marcador): number {
  return ORDEN[a.color] - ORDEN[b.color] || Number(a.destacado) - Number(b.destacado);
}

/** Forma del semáforo en un viewBox de 14 (círculo, triángulo, rombo, anillo) como SVG en texto, para Leaflet. */
export function formaSvg(color: ColorEstado, tam: number): string {
  const f = `var(--estado-${color})`;
  const forma =
    color === "verde"
      ? `<circle cx="7" cy="7" r="6" fill="${f}"/>`
      : color === "amarillo"
        ? `<path d="M7 1 L13 12.5 H1 Z" fill="${f}" stroke="var(--text)" stroke-width="0.8"/>`
        : color === "rojo"
          ? `<path d="M7 0.5 L13.5 7 L7 13.5 L0.5 7 Z" fill="${f}"/>`
          : `<circle cx="7" cy="7" r="5" fill="none" stroke="${f}" stroke-width="2.5"/>`;
  return `<svg width="${tam}" height="${tam}" viewBox="0 0 14 14" aria-hidden="true">${forma}</svg>`;
}
