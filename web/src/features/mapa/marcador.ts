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

/**
 * Separa los marcadores que caen casi en el mismo punto (en pixeles de pantalla): los de un mismo
 * grupo se reparten en un círculo alrededor de su centro, para que ninguno tape a otro.
 * Devuelve el desplazamiento [dx, dy] de cada id; los que no chocan quedan en [0, 0].
 */
export function separarEncimados(
  puntos: { id: string; x: number; y: number }[],
  distancia: number,
): Map<string, [number, number]> {
  const grupos: { x: number; y: number; ids: string[] }[] = [];
  for (const p of puntos) {
    const g = grupos.find((c) => Math.hypot(c.x - p.x, c.y - p.y) < distancia);
    if (g) g.ids.push(p.id);
    else grupos.push({ x: p.x, y: p.y, ids: [p.id] });
  }
  const salida = new Map<string, [number, number]>();
  for (const g of grupos) {
    const n = g.ids.length;
    if (n === 1) {
      salida.set(g.ids[0], [0, 0]);
      continue;
    }
    // Radio con el que dos vecinos del círculo quedan a `distancia` uno de otro.
    const radio = distancia / 2 / Math.sin(Math.PI / n);
    g.ids.forEach((id, k) => {
      const angulo = Math.PI + (2 * Math.PI * k) / n;
      salida.set(id, [radio * Math.cos(angulo), radio * Math.sin(angulo)]);
    });
  }
  return salida;
}

/** Diámetro de la forma del marcador: las maquetas van más grandes. */
export function tamMarcador(mk: Marcador): number {
  return mk.destacado ? 30 : 22;
}

/** El botón de un marcador como HTML en texto, igual en Leaflet y en la vista 3D. */
export function htmlMarcador(mk: Marcador): string {
  const t = tamMarcador(mk);
  const etiqueta = mk.etiqueta.replace(/"/g, "&quot;");
  return `<button type="button" class="marcador-mapa" data-estado="${mk.color}" aria-label="${etiqueta}" title="${etiqueta}" style="width:${t + 10}px;height:${t + 10}px;display:grid;place-items:center;border-radius:999px;background:var(--surface);border:${mk.destacado ? "2px solid var(--text)" : `1px ${mk.simulado ? "dashed" : "solid"} var(--line)`};cursor:pointer;padding:0">${formaSvg(mk.color, t)}</button>`;
}
