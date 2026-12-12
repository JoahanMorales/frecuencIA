import type { NodoEstado, Rectangulo, ZonaPiso, Zonas } from "../../lib/datos";

export const MIN_REFERENCIAS = 3;

/** Qué falta para poder medir con estas zonas, o null si ya alcanzan. */
export function loQueFalta(zonas: Zonas | null): string | null {
  const pisos = zonas?.pisos.length ?? 0;
  const referencias = zonas?.referencias.length ?? 0;
  if (pisos === 0) return "Falta marcar al menos un piso";
  const faltan = MIN_REFERENCIAS - referencias;
  if (faltan === 1) return "Falta 1 referencia";
  if (faltan > 1) return `Faltan ${faltan} referencias`;
  return null;
}

/** El número de piso de cada rectángulo, en su mismo orden: el piso 1 es el más bajo del cuadro. */
export function numerosDePiso(pisos: Rectangulo[]): number[] {
  const orden = pisos.map((_, i) => i).sort((a, b) => pisos[b].y + pisos[b].alto - (pisos[a].y + pisos[a].alto));
  const numeros: number[] = Array.from({ length: pisos.length }, () => 0);
  orden.forEach((original, k) => {
    numeros[original] = k + 1;
  });
  return numeros;
}

export function numerarPisos(pisos: Rectangulo[]): ZonaPiso[] {
  const numeros = numerosDePiso(pisos);
  return pisos.map((p, i) => ({ x: p.x, y: p.y, ancho: p.ancho, alto: p.alto, n: numeros[i] }));
}

/** Avisos para el operador: luz, cuadros por segundo y lo que diga el nodo. */
export function avisosDelNodo(nodo: NodoEstado): string[] {
  const avisos: string[] = [];
  if (nodo.luz_suficiente === false) avisos.push("Falta luz: acerca una lámpara a la maqueta o abre la cortina.");
  if (nodo.fps_suficiente === false) {
    const fps = nodo.fps_real === null ? "menos" : nodo.fps_real.toFixed(1);
    avisos.push(`La cámara entrega ${fps} cuadros por segundo; se necesitan al menos 25.`);
  }
  return [...avisos, ...nodo.avisos];
}
