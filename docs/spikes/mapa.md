# Spike · Mapa base de la CDMX que funciona sin internet (PU-006)

Resultado: `web/public/mapa/cdmx.geojson` (112 KB) trae el contorno de la Ciudad de México y sus 16 alcaldías. La app lo sirve en `/mapa/cdmx.geojson`, así que el mapa se dibuja aunque las teselas de OpenStreetMap no carguen.

## Fuente y licencia

| Dato | Valor |
|---|---|
| Conjunto | «Límite de Alcaldías (áreas geoestadísticas municipales)» |
| Página de origen | https://datos.cdmx.gob.mx/dataset/alcaldias |
| Publica | Portal de Datos Abiertos de la CDMX; autor y responsable declarados: Instituto Nacional de Estadística y Geografía (INEGI) |
| Origen de los polígonos | Marco Geoestadístico 2020 del INEGI, según la descripción del conjunto (https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463807469) |
| Recurso descargado | GeoJSON «Limite de las Alcaldías»: https://datos.cdmx.gob.mx/dataset/bae265a8-d1f6-4614-b399-4184bc93e027/resource/deb5c583-84e2-4e07-a706-1b3a0dbc99b0/download/deb5c583-84e2-4e07-a706-1b3a0dbc99b0.json |
| Descargado | 12 dic 2026 · 774 029 bytes · SHA-256 `c02e3bb3e42281cf874b8e26b68514a7f34189b6209af51e79f7d1a87b0f1285` |
| Licencia | La página de origen dice, en su apartado «Licencias»: `CC-BY-4.0-ESP` (Creative Commons Atribución 4.0). La API del portal devuelve el mismo identificador y ningún enlace al texto legal |
| Texto de la licencia | https://creativecommons.org/licenses/by/4.0/deed.es (enlace general de Creative Commons; el portal no enlaza uno propio) |

La licencia pide dar crédito, enlazar la licencia e indicar si se hicieron cambios. Los cambios están en «Qué se le hizo al archivo».

Pendiente para un humano: la ficha del Marco Geoestadístico en el sitio del INEGI no se abrió en este spike; si el INEGI pide una forma de cita propia, se añade a la atribución.

### Atribución que debe verse en pantalla

- Con teselas de OpenStreetMap: `© Colaboradores de OpenStreetMap`, con enlace a https://www.openstreetmap.org/copyright (datos bajo ODbL).
- Siempre que se dibuje la capa local (con o sin teselas): `Límites de alcaldías: INEGI, Marco Geoestadístico 2020, vía Datos Abiertos CDMX (CC BY 4.0), simplificados`, con enlace a https://datos.cdmx.gob.mx/dataset/alcaldias.

Las dos van en el control de atribución de Leaflet (esquina inferior derecha), que debe quedar visible a 1280×720. Sin internet solo se muestra la segunda: no hay datos de OpenStreetMap en pantalla.

## Qué trae el archivo

`FeatureCollection` en WGS 84 (longitud, latitud), 17 elementos:

| `properties.tipo` | Cuántos | `nombre` | `cvegeo` | Geometría |
|---|---|---|---|---|
| `contorno` | 1 (el primero) | `Ciudad de México` | `09` | `Polygon` |
| `alcaldia` | 16 | nombre oficial (`Cuauhtémoc`, `Gustavo A. Madero`, …) | clave INEGI (`09002` a `09017`) | `Polygon` |

En la raíz lleva además `fuente`, `fuente_url`, `licencia` y `modificado`, para que el archivo no circule sin su crédito.

### Qué se le hizo al archivo

1. Simplificación de las 16 alcaldías con tolerancia de 0.0002 grados (unos 20 m), conservando los bordes compartidos (`shapely.coverage_simplify`): de 17 220 a 4 649 vértices. El área de cada alcaldía cambia menos de 0.01 %.
2. Coordenadas redondeadas a 5 decimales (alrededor de 1 m).
3. El contorno de la ciudad no viene en la fuente: es el anillo exterior de la unión de las 16 alcaldías. El archivo de origen deja rendijas entre alcaldías vecinas (135, la mayor de unos 450 m², en total 0.0003 % del área); se descartan en el contorno y siguen existiendo entre los polígonos de las alcaldías, invisibles a la escala de la ciudad.
4. Propiedades reducidas a `tipo`, `nombre` y `cvegeo`.

No sirve para medir ni para decidir a qué alcaldía pertenece un predio: es un fondo de mapa.

## Encuadre inicial

- Caja de la ciudad: sur 19.04824, oeste −99.36492, norte 19.59276, este −98.94030.
- Centro: `[19.3205, -99.1526]` (centro de la caja) · zoom `10`.
- A zoom 10 la ciudad mide cerca de 310 × 420 px, así que cabe completa en el mapa a 1280×720 con el panel lateral. A zoom 11 mide unos 840 px de alto y ya no cabe. (Cálculo con teselas de 256 px; no se probó en un navegador en este spike.)
- Mejor que fijar el zoom: `map.fitBounds([[19.04824, -99.36492], [19.59276, -98.94030]], { padding: [16, 16] })`, y `zoomSnap: 0.25` si se quiere aprovechar el alto.
- `maxBounds` con medio grado de margen alrededor de la caja y `minZoom: 9`, para que nadie se pierda fuera de la ciudad.

## Cómo dibujarlo en Leaflet

Leaflet y su CSS se instalan con npm y van en el paquete de la web; nada se carga de una CDN, porque la demo corre sin internet.

La capa local se dibuja **siempre**, debajo de las teselas. Con internet, las teselas la tapan; sin internet, es lo que queda. Así no hay que detectar la falta de red para que haya mapa; el evento `tileerror` solo cambia el rótulo.

```js
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const CAJA = [[19.04824, -99.36492], [19.59276, -98.94030]];
const CREDITO_LOCAL =
  '<a href="https://datos.cdmx.gob.mx/dataset/alcaldias">Límites de alcaldías: INEGI, Marco Geoestadístico 2020, ' +
  "vía Datos Abiertos CDMX</a> (CC BY 4.0), simplificados";

const mapa = L.map(elemento, { minZoom: 9, maxBounds: L.latLngBounds(CAJA).pad(0.5) });
mapa.fitBounds(CAJA, { padding: [16, 16] });

// 1. Respaldo local: siempre presente, en un panel por debajo de las teselas.
mapa.createPane("respaldo").style.zIndex = 150; // tilePane es 200
const datos = await (await fetch("/mapa/cdmx.geojson")).json();
L.geoJSON(datos, {
  pane: "respaldo",
  interactive: false,
  attribution: CREDITO_LOCAL,
  style: (f) =>
    f.properties.tipo === "contorno"
      ? { className: "mapa-contorno", fill: true, weight: 2 }
      : { className: "mapa-alcaldia", fill: false, weight: 1 },
}).addTo(mapa);

// 2. Teselas de OpenStreetMap encima.
const teselas = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">Colaboradores de OpenStreetMap</a>',
}).addTo(mapa);

// 3. Si una tesela falla, se quitan todas (y su atribución) y se avisa.
teselas.once("tileerror", () => {
  mapa.removeLayer(teselas);
  alFaltarTeselas(); // la pantalla dice «Mapa base sin conexión: contorno local»
});
```

Notas para PU-020:

- Los colores del contorno y de las alcaldías salen de los tokens de `web/DESIGN.md` mediante las clases `mapa-contorno` y `mapa-alcaldia` (Leaflet dibuja SVG; `stroke` y `fill` se pueden fijar en CSS). Verde, amarillo y rojo quedan para el semáforo.
- Una tesela que falla una vez no siempre significa que no hay red. Lo simple para la demo es lo de arriba (a la primera falla, respaldo); se puede volver a intentar al recargar.
- Para la prueba `sin_teselas_se_dibuja_el_contorno_local` basta emitir `tileerror` sobre la capa de teselas y comprobar que la capa `respaldo` sigue en el mapa y que la atribución de OpenStreetMap desapareció.
- Los nombres de las alcaldías se pueden rotular con `properties.nombre` solo en el modo de respaldo; con teselas ya vienen en el mapa.
- La política de uso de las teselas de OpenStreetMap no admite uso intensivo; para un piloto hace falta un proveedor de teselas propio. Ver https://operations.osmfoundation.org/policies/tiles/.

## Cómo se regenera

El archivo se hizo una vez con un guion de Python (Shapely 2.1) fuera del repositorio. Pasos: descargar el recurso GeoJSON de arriba, `shapely.coverage_simplify(poligonos, 0.0002)`, `shapely.union_all` y su anillo exterior para el contorno, redondear a 5 decimales, y escribir primero el contorno y luego las alcaldías ordenadas por `CVEGEO`.
