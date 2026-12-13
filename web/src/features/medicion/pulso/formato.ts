// Formato de lo que se muestra. Aquí no se calcula ninguna cifra: solo se escribe la que llegó de la API.
const ZONA = "America/Mexico_City";

export function hora(tiempo: string): string {
  return new Date(tiempo).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: ZONA });
}

export function dia(tiempo: string): string {
  return new Date(tiempo).toLocaleDateString("es-MX", { day: "numeric", month: "short", timeZone: ZONA });
}

export function diaYHora(tiempo: string): string {
  return `${dia(tiempo)}, ${hora(tiempo)}`;
}

export const hz = (v: number): string => v.toFixed(2);

/** Un decimal, con el signo menos tipográfico cuando la frecuencia subió. */
export const pct = (v: number): string => v.toFixed(1).replace("-", "−");

export const plural = (n: number, uno: string, varios: string): string => `${n} ${n === 1 ? uno : varios}`;
