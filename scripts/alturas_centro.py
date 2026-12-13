"""Genera `web/public/mapa/edificios-centro.json`: huellas de edificios del centro de la CDMX con su altura.

    uv run --with overturemaps --with rasterio --with shapely python scripts/alturas_centro.py

Fuentes (se descargan al correr; nada se inventa):
- Huellas: Overture Maps, tema `buildings` (OpenStreetMap, ODbL; Google Open Buildings y Microsoft ML Buildings, CC BY 4.0).
- Alturas: Open Buildings 2.5D Temporal v1 de Google Research, año 2023 (CC BY 4.0), estimadas con imágenes Sentinel-2.
  El ráster llega a 100 m como máximo; cuando OpenStreetMap trae la altura o los niveles del edificio, ese dato manda.

Cada edificio sale como `[h, o, anillos]`: `h` en metros y `o` = `osm` (altura o niveles de OpenStreetMap) u `ob`
(estimación del ráster).
Un edificio sin dato en ninguna fuente sale con `h: null`; el mapa lo dibuja bajo y no le pone una altura supuesta.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import transform as reproyectar
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds
from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "web" / "public" / "mapa" / "edificios-centro.json"
# oeste, sur, este, norte: del Bosque de Chapultepec al oriente del Zócalo, de la Roma Norte a Tlatelolco.
ZONA = (-99.180, 19.410, -99.118, 19.452)
CUBETA = "https://storage.googleapis.com/open-buildings-temporal-data/v1"
MANIFIESTOS = ("85_EPSG_32614_2023_06_30", "87_EPSG_32614_2023_06_30")
UTM = "EPSG:32614"
PASO_M = 2.0  # el ráster se publica a 0.5 m con una resolución efectiva de 4 m
PRESENCIA_MINIMA = 0.2
METROS_POR_NIVEL = 3.2
AREA_MINIMA_M2 = 12.0


def teselas_del_raster(oeste: float, sur: float, este: float, norte: float) -> list[str]:
    """Los GeoTIFF de 2023 que tocan la zona, en coordenadas UTM 14N."""
    urls = []
    for nombre in MANIFIESTOS:
        with urllib.request.urlopen(f"{CUBETA}/manifests/{nombre}.json") as r:
            manifiesto = json.load(r)
        for conjunto in manifiesto["tilesets"]:
            for fuente in conjunto["sources"]:
                a, d = fuente["affineTransform"], fuente["dimensions"]
                x0, y1 = a["translateX"], a["translateY"]
                x1, y0 = x0 + d["width"] * a["scaleX"], y1 + d["height"] * a["scaleY"]
                if x0 < este and x1 > oeste and y0 < norte and y1 > sur:
                    # `uriPrefix` termina a media ruta (…/geotiffs/8) y cada uri la completa.
                    urls.append(manifiesto["uriPrefix"].replace("gs://", "https://storage.googleapis.com/") + fuente["uris"][0])
    return urls


def leer_alturas(limites: tuple[float, float, float, float]) -> tuple[np.ndarray, np.ndarray, rasterio.Affine]:
    oeste, sur, este, norte = limites
    ancho, alto = round((este - oeste) / PASO_M), round((norte - sur) / PASO_M)
    transformacion = from_origin(oeste, norte, PASO_M, PASO_M)
    altura = np.zeros((alto, ancho), dtype=np.float32)
    presencia = np.zeros((alto, ancho), dtype=np.float32)
    urls = teselas_del_raster(*limites)
    if not urls:
        sys.exit("Ninguna tesela de Open Buildings 2.5D Temporal cubre la zona.")
    for url in urls:
        print("  raster:", url)
        with rasterio.open(url) as tif:
            v = from_bounds(oeste, sur, este, norte, tif.transform)
            # Banda 2: altura en metros. Banda 3: confianza de que el pixel sea edificio.
            datos = tif.read([2, 3], window=v, out_shape=(2, alto, ancho), boundless=True, fill_value=0, resampling=Resampling.average)
        h, p = datos
        valido = (p > presencia) & (h >= 0)
        altura[valido], presencia[valido] = h[valido], p[valido]
    return altura, presencia, transformacion


def descargar_huellas(destino: Path) -> list[dict]:
    oeste, sur, este, norte = ZONA
    subprocess.run(
        ["overturemaps", "download", f"--bbox={oeste},{sur},{este},{norte}", "-f", "geojson", "--type=building", "-o", str(destino)],
        check=True,
    )
    return json.loads(destino.read_text(encoding="utf-8"))["features"]


def altura_osm(p: dict) -> float | None:
    if p.get("height"):
        return float(p["height"])
    if p.get("num_floors"):
        return float(p["num_floors"]) * METROS_POR_NIVEL
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--huellas", type=Path, help="GeoJSON de Overture ya descargado (para no bajarlo otra vez)")
    args = parser.parse_args()

    if args.huellas:
        huellas = json.loads(args.huellas.read_text(encoding="utf-8"))["features"]
    else:
        with tempfile.TemporaryDirectory() as tmp:
            huellas = descargar_huellas(Path(tmp) / "huellas.geojson")
    print(f"{len(huellas)} huellas de Overture")

    xs, ys = reproyectar("EPSG:4326", UTM, [ZONA[0], ZONA[2], ZONA[0], ZONA[2]], [ZONA[1], ZONA[1], ZONA[3], ZONA[3]])
    limites = (min(xs) - 50, min(ys) - 50, max(xs) + 50, max(ys) + 50)
    altura, presencia, transformacion = leer_alturas(limites)

    # Cada huella se pinta con su número en la misma rejilla del ráster y se toma el percentil 75 de sus pixeles.
    validas, formas = [], []
    for f in huellas:
        g = f["geometry"]
        if g["type"] not in ("Polygon", "MultiPolygon") or f["properties"].get("is_underground"):
            continue
        utm = shape(transform_geom("EPSG:4326", UTM, g))
        if utm.area < AREA_MINIMA_M2:
            continue
        validas.append(f)
        formas.append((utm, len(validas)))
    etiquetas = features.rasterize(formas, out_shape=altura.shape, transform=transformacion, fill=0, dtype="int32")
    dentro = (etiquetas > 0) & (presencia >= PRESENCIA_MINIMA)
    ids, alturas = etiquetas[dentro], altura[dentro]
    orden = np.lexsort((alturas, ids))
    ids, alturas = ids[orden], alturas[orden]
    inicio = np.searchsorted(ids, np.arange(1, len(validas) + 1), side="left")
    fin = np.searchsorted(ids, np.arange(1, len(validas) + 1), side="right")

    salida, cuenta = [], {"osm": 0, "ob": 0, "sin dato": 0}
    for i, f in enumerate(validas):
        h, origen = altura_osm(f["properties"]), "osm"
        if h is None and fin[i] > inicio[i]:
            h, origen = float(alturas[inicio[i] + int(0.75 * (fin[i] - inicio[i] - 1))]), "ob"
        if h is None or h < 2.0:
            h, origen = None, None
        cuenta[origen or "sin dato"] += 1
        # Formato compacto: cada anillo es una lista plana de enteros en millonésimas de grado; el primer
        # punto va respecto a la esquina suroeste de la zona y los demás respecto al punto anterior.
        geometria = shape(f["geometry"]).simplify(0.000004, preserve_topology=True)
        for poligono in getattr(geometria, "geoms", [geometria]):
            anillos = []
            for anillo in [poligono.exterior, *poligono.interiors]:
                plano, x0, y0 = [], ZONA[0], ZONA[1]
                for x, y in anillo.coords:
                    dx, dy = round((x - x0) * 1e6), round((y - y0) * 1e6)
                    plano += [dx, dy]
                    x0, y0 = x0 + dx / 1e6, y0 + dy / 1e6
                anillos.append(plano)
            salida.append([None if h is None else round(h, 1), origen, anillos])

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    documento = {
        "zona": list(ZONA),
        "fuentes": "Huellas: Overture Maps (OpenStreetMap, ODbL; Google Open Buildings y Microsoft ML Buildings, CC BY 4.0). "
        "Alturas: Open Buildings 2.5D Temporal 2023, Google Research (CC BY 4.0), y OpenStreetMap donde trae el dato.",
        "edificios": salida,
    }
    SALIDA.write_text(json.dumps(documento, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"{len(salida)} edificios en {SALIDA.relative_to(RAIZ)} ({SALIDA.stat().st_size / 1e6:.1f} MB): {cuenta}")


if __name__ == "__main__":
    main()
