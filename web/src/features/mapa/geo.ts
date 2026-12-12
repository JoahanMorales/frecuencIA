import { useEffect, useState } from "react";

// Contorno local de la CDMX (web/public/mapa/cdmx.geojson, PU-006): la capa que siempre se dibuja.
export type Anillo = [number, number][];
export type GeoCdmx = {
  features: { properties: { tipo?: string; nombre?: string }; geometry: { type: string; coordinates: unknown } }[];
};

export const RUTA_CONTORNO = "/mapa/cdmx.geojson";
export const CENTRO_CDMX: [number, number] = [19.36, -99.13];
export const ZOOM_INICIAL = 10;
export const ATRIBUCION_LOCAL =
  "Límites de alcaldías: INEGI, Marco Geoestadístico 2020, vía Datos Abiertos CDMX (CC BY 4.0), simplificados";
export const URL_ATRIBUCION_LOCAL = "https://datos.cdmx.gob.mx/dataset/alcaldias";

export function anillos(g: GeoCdmx["features"][number]["geometry"]): Anillo[] {
  if (g.type === "Polygon") return g.coordinates as Anillo[];
  if (g.type === "MultiPolygon") return (g.coordinates as Anillo[][]).flat();
  return [];
}

export function useContorno(): { geo: GeoCdmx | null; falla: boolean } {
  const [geo, setGeo] = useState<GeoCdmx | null>(null);
  const [falla, setFalla] = useState(false);
  useEffect(() => {
    let vivo = true;
    fetch(RUTA_CONTORNO)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d: GeoCdmx) => vivo && setGeo(d))
      .catch(() => vivo && setFalla(true));
    return () => {
      vivo = false;
    };
  }, []);
  return { geo, falla };
}

/**
 * ¿Cargan las teselas de OpenStreetMap? Pide una tesela de la CDMX con tiempo límite.
 * En la demo sin internet responde false y el mapa usa solo el contorno local.
 */
export function probarTeselasOsm(limiteMs = 2500): Promise<boolean> {
  return new Promise((resolver) => {
    if (typeof Image === "undefined" || (typeof navigator !== "undefined" && navigator.onLine === false)) {
      resolver(false);
      return;
    }
    const img = new Image();
    const reloj = setTimeout(() => resolver(false), limiteMs);
    img.onload = () => {
      clearTimeout(reloj);
      resolver(true);
    };
    img.onerror = () => {
      clearTimeout(reloj);
      resolver(false);
    };
    img.src = "https://tile.openstreetmap.org/10/229/458.png";
  });
}
