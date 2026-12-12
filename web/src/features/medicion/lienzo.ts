import { useEffect, useRef, useState } from "react";

/** Mide el ancho y alto de una caja; sin ResizeObserver (pruebas) se queda con el tamaño inicial. */
export function useTamano<T extends HTMLElement>(inicial: { W: number; H: number }) {
  const caja = useRef<T>(null);
  const [tam, setTam] = useState(inicial);
  useEffect(() => {
    const el = caja.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const medir = () => setTam({ W: Math.max(200, el.clientWidth), H: Math.max(140, el.clientHeight) });
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return { caja, ...tam };
}
