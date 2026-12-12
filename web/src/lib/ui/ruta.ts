import { useEffect, useState } from "react";

// Rutas por hash: la demo se sirve como archivos estáticos desde FastAPI, sin servidor de rutas.
// #/ landing · #/mapa · #/edificio/:id · #/medicion · #/informe/:id
export type Ruta = { patron: string; params: Record<string, string>; hash: string };

export function leerHash(hash: string = typeof window === "undefined" ? "" : window.location.hash): string {
  const limpio = hash.replace(/^#/, "");
  return limpio.startsWith("/") ? limpio : `/${limpio}`;
}

/** Compara un hash con un patrón tipo `/edificio/:id`; devuelve los parámetros o null. */
export function coincide(patron: string, camino: string): Record<string, string> | null {
  const p = patron.split("/").filter(Boolean);
  const c = camino.split("?")[0].split("/").filter(Boolean);
  if (p.length !== c.length) return null;
  const params: Record<string, string> = {};
  for (let i = 0; i < p.length; i++) {
    if (p[i].startsWith(":")) params[p[i].slice(1)] = decodeURIComponent(c[i]);
    else if (p[i] !== c[i]) return null;
  }
  return params;
}

export function useHash(): string {
  const [hash, setHash] = useState(() => leerHash());
  useEffect(() => {
    const alCambiar = () => setHash(leerHash());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);
  return hash;
}

/** La ruta actual resuelta contra una lista de patrones (el primero que coincide gana). */
export function useRuta(patrones: string[]): Ruta | null {
  const hash = useHash();
  for (const patron of patrones) {
    const params = coincide(patron, hash);
    if (params) return { patron, params, hash };
  }
  return null;
}

export function ir(camino: string) {
  window.location.hash = camino.startsWith("#") ? camino : `#${camino}`;
}
