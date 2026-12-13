import { useEffect, useRef, useState } from "react";

import {
  ATRIBUCION_3D,
  CAMARA,
  ESPERA_CARGA_MS,
  ZOCALO,
  cargarEdificios,
  estiloCiudad,
  paletaDelMapa,
  paletaDeTokens,
  type MapLibre,
  type Mapa,
} from "./ciudad3d";
import { ATRIBUCION_LOCAL, URL_ATRIBUCION_LOCAL, type GeoCdmx } from "./geo";
import { htmlMarcador, ordenDeDibujo, separarEncimados, type Marcador } from "./marcador";

const SEPARACION = 44;
// Con todos los marcadores dentro de este tramo (grados) se queda en la vista de calle sobre el Zócalo.
const TRAMO_CERCANO = 0.01;

// Mapa con internet y WebGL: la ciudad en 3D. Si no carga, `alFallar` devuelve el centro de mando al mapa plano.
export function Mapa3D({
  cargar,
  geo,
  marcadores,
  alAbrir,
  alFallar,
}: {
  cargar: () => Promise<MapLibre>;
  geo: GeoCdmx | null;
  marcadores: Marcador[];
  alAbrir: (id: string) => void;
  alFallar: () => void;
}) {
  const caja = useRef<HTMLDivElement>(null);
  const [listo, setListo] = useState<{ gl: MapLibre; mapa: Mapa } | null>(null);
  const entro = useRef(false);

  useEffect(() => {
    let vivo = true;
    let mapa: Mapa | null = null;
    let cargado = false;
    const fallar = () => {
      if (vivo && !cargado) alFallar();
    };
    const reloj = setTimeout(fallar, ESPERA_CARGA_MS);
    cargar()
      .then((gl) => {
        if (!vivo || !caja.current) return;
        mapa = new gl.Map({
          container: caja.current,
          style: estiloCiudad(paletaDelMapa()),
          center: ZOCALO,
          ...CAMARA,
          maxPitch: 70,
          canvasContextAttributes: { antialias: true },
          attributionControl: false,
        });
        mapa.addControl(
          new gl.AttributionControl({
            // La atribución completa ocupa tres renglones sobre el mapa: queda plegada tras su botón.
            compact: true,
            customAttribution: `${ATRIBUCION_3D} · <a href="${URL_ATRIBUCION_LOCAL}">${ATRIBUCION_LOCAL}</a>`,
          }),
          "bottom-right",
        );
        // Un error antes de terminar de cargar (sin red, estilo o teselas caídas) manda al mapa plano.
        mapa.on("error", fallar);
        const m = mapa;
        mapa.on("load", () => {
          cargado = true;
          clearTimeout(reloj);
          // La atribución se lee sobre los edificios: fondo sólido, como la leyenda.
          const atribucion = caja.current?.querySelector<HTMLElement>(".maplibregl-ctrl-attrib");
          if (atribucion) {
            Object.assign(atribucion.style, { background: "var(--surface)", color: "var(--text-2)", fontSize: "14px", fontFamily: "var(--body)" });
            // Plegada (pantalla angosta) empieza cerrada: abierta taparía un tercio del mapa.
            if (atribucion.classList.contains("maplibregl-compact")) {
              atribucion.classList.remove("maplibregl-compact-show");
              atribucion.removeAttribute("open");
            }
          }
          if (vivo) setListo({ gl, mapa: m });
        });
      })
      .catch(fallar);
    return () => {
      vivo = false;
      clearTimeout(reloj);
      mapa?.remove();
    };
  }, [cargar, alFallar]);

  useEffect(() => {
    if (!listo || !geo) return;
    const fuente = listo.mapa.getSource("alcaldias");
    if (fuente) {
      fuente.setData(geo);
      return;
    }
    listo.mapa.addSource("alcaldias", { type: "geojson", data: geo });
    listo.mapa.addLayer(
      { id: "alcaldias", type: "line", source: "alcaldias", paint: { "line-color": paletaDeTokens().marca, "line-width": 1.5, "line-opacity": 0.5 } },
      "muros",
    );
  }, [listo, geo]);

  // Los edificios con su altura llegan aparte; si el archivo falta, quedan las huellas planas de las teselas.
  useEffect(() => {
    if (!listo) return;
    let vivo = true;
    cargarEdificios()
      .then((edificios) => vivo && listo.mapa.getSource("edificios")?.setData(edificios))
      .catch(() => undefined);
    return () => {
      vivo = false;
    };
  }, [listo]);

  // Encuadre: las maquetas juntas se ven a nivel de calle; con el simulacro de ciudad, todas a la vez.
  const tramo = marcadores.length
    ? [
        Math.min(...marcadores.map((m) => m.lon)),
        Math.min(...marcadores.map((m) => m.lat)),
        Math.max(...marcadores.map((m) => m.lon)),
        Math.max(...marcadores.map((m) => m.lat)),
      ].join(",")
    : "";
  useEffect(() => {
    if (!listo || !tramo) return;
    const [oeste, sur, este, norte] = tramo.split(",").map(Number);
    if (este - oeste < TRAMO_CERCANO && norte - sur < TRAMO_CERCANO) {
      const centro = [(oeste + este) / 2, (sur + norte) / 2];
      const quieto = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? true;
      if (!entro.current && !quieto && listo.mapa.easeTo) {
        // Entrada: la cámara baja desde lejos hasta la vista de calle, una sola vez.
        listo.mapa.jumpTo({ center: centro, zoom: CAMARA.zoom - 1.6, pitch: 20, bearing: CAMARA.bearing - 50 });
        listo.mapa.easeTo({ center: centro, ...CAMARA, duration: 3200 });
      } else {
        listo.mapa.jumpTo({ center: centro, ...CAMARA });
      }
      entro.current = true;
    } else {
      listo.mapa.fitBounds([[oeste, sur], [este, norte]], { padding: 48, pitch: 45, bearing: CAMARA.bearing, animate: false });
    }
  }, [listo, tramo]);

  useEffect(() => {
    if (!listo) return;
    const { gl, mapa } = listo;
    const puestos = [...marcadores].sort(ordenDeDibujo).map((mk) => {
      const sobre = document.createElement("div");
      sobre.innerHTML = htmlMarcador(mk);
      const boton = sobre.firstElementChild as HTMLElement;
      boton.addEventListener("click", () => alAbrir(mk.id));
      return { mk, gl: new gl.Marker({ element: boton, anchor: "center" }).setLngLat([mk.lon, mk.lat]).addTo(mapa) };
    });
    const separar = () => {
      // En pixeles de pantalla: depende del zoom y del giro, así que se recalcula al mover la cámara.
      const desplazados = separarEncimados(
        puestos.map(({ mk }) => ({ id: mk.id, ...mapa.project([mk.lon, mk.lat]) })),
        SEPARACION,
      );
      for (const { mk, gl: marcador } of puestos) marcador.setOffset(desplazados.get(mk.id) ?? [0, 0]);
    };
    separar();
    mapa.on("moveend", separar);
    return () => {
      mapa.off("moveend", separar);
      for (const { gl: marcador } of puestos) marcador.remove();
    };
  }, [listo, marcadores, alAbrir]);

  return (
    <div
      ref={caja}
      role="region"
      aria-label="Mapa 3D de la Ciudad de México con los edificios a su altura"
      aria-busy={listo === null}
      style={{ height: "100%", width: "100%", background: "var(--text)" }}
    />
  );
}
