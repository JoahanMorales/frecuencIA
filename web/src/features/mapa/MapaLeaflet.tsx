import "leaflet/dist/leaflet.css";

import L from "leaflet";
import { useEffect, useRef } from "react";

import { ATRIBUCION_LOCAL, CENTRO_CDMX, URL_ATRIBUCION_LOCAL, ZOOM_INICIAL, type GeoCdmx } from "./geo";
import { formaSvg, ordenDeDibujo, separarEncimados, type Marcador } from "./marcador";

// Diámetro del marcador más grande (30 + 10 de aro) y un poco de aire, en pixeles.
const SEPARACION = 44;

// Mapa con internet: Leaflet con teselas de OpenStreetMap y el contorno local encima.
export function MapaLeaflet({
  geo,
  marcadores,
  alAbrir,
  alFallarTeselas,
}: {
  geo: GeoCdmx | null;
  marcadores: Marcador[];
  alAbrir: (id: string) => void;
  alFallarTeselas: () => void;
}) {
  const caja = useRef<HTMLDivElement>(null);
  const mapa = useRef<L.Map | null>(null);
  const capaMarcadores = useRef<L.LayerGroup | null>(null);
  const capaContorno = useRef<L.GeoJSON | null>(null);

  useEffect(() => {
    if (!caja.current || mapa.current) return;
    const m = L.map(caja.current, { zoomControl: true, attributionControl: true }).setView(CENTRO_CDMX, ZOOM_INICIAL);
    m.attributionControl.setPrefix(false);
    // Teselas apagadas: el color del mapa es solo para el semáforo de los edificios.
    const panelTeselas = m.getPane("tilePane");
    if (panelTeselas) panelTeselas.style.filter = "saturate(0.25) brightness(1.04)";
    let fallas = 0;
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">Colaboradores de OpenStreetMap</a>',
    })
      .on("tileerror", () => {
        fallas += 1;
        if (fallas >= 4) alFallarTeselas();
      })
      .addTo(m);
    m.attributionControl.addAttribution(`<a href="${URL_ATRIBUCION_LOCAL}">${ATRIBUCION_LOCAL}</a>`);
    capaMarcadores.current = L.layerGroup().addTo(m);
    mapa.current = m;
    return () => {
      m.remove();
      mapa.current = null;
    };
  }, [alFallarTeselas]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !geo) return;
    capaContorno.current?.remove();
    capaContorno.current = L.geoJSON(geo as unknown as GeoJSON.GeoJsonObject, {
      style: (f) => ({
        color: getComputedStyle(document.documentElement).getPropertyValue("--accent").trim(),
        weight: f?.properties?.tipo === "contorno" ? 2.5 : 1,
        opacity: 0.6,
        fill: false,
      }),
      interactive: false,
    }).addTo(m);
  }, [geo]);

  useEffect(() => {
    const capa = capaMarcadores.current;
    const m = mapa.current;
    if (!capa || !m) return;
    const dibujar = () => {
      // Separación en pixeles de pantalla: depende del zoom, así que se recalcula al cambiarlo.
      const desplazados = separarEncimados(
        marcadores.map((mk) => {
          const p = m.latLngToLayerPoint([mk.lat, mk.lon]);
          return { id: mk.id, x: p.x, y: p.y };
        }),
        SEPARACION,
      );
      capa.clearLayers();
      for (const mk of [...marcadores].sort(ordenDeDibujo)) {
        const t = mk.destacado ? 30 : 22;
        const [dx, dy] = desplazados.get(mk.id) ?? [0, 0];
        const icono = L.divIcon({
          className: "",
          iconSize: [t + 10, t + 10],
          iconAnchor: [(t + 10) / 2 - dx, (t + 10) / 2 - dy],
          html: `<button type="button" class="marcador-mapa" data-estado="${mk.color}" aria-label="${mk.etiqueta.replace(/"/g, "&quot;")}" title="${mk.etiqueta.replace(/"/g, "&quot;")}" style="width:${t + 10}px;height:${t + 10}px;display:grid;place-items:center;border-radius:999px;background:var(--surface);border:${mk.destacado ? "2px solid var(--text)" : `1px ${mk.simulado ? "dashed" : "solid"} var(--line)`};cursor:pointer;padding:0">${formaSvg(mk.color, t)}</button>`,
        });
        L.marker([mk.lat, mk.lon], { icon: icono, keyboard: false, zIndexOffset: mk.color === "rojo" ? 1000 : 0 })
          .on("click", () => alAbrir(mk.id))
          .addTo(capa);
      }
    };
    dibujar();
    m.on("zoomend", dibujar);
    return () => {
      m.off("zoomend", dibujar);
    };
  }, [marcadores, alAbrir]);

  return <div ref={caja} role="region" aria-label="Mapa de la Ciudad de México con teselas de OpenStreetMap" style={{ height: "100%", width: "100%" }} />;
}
