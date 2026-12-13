"""Formas de una medición: contornos, trayectorias y foto de referencia (docs/formas.md).

Cada medición puede llevar sus formas: qué contorno tenía cada zona sobre la foto de
referencia y por dónde pasó su centroide. Se guardan como un JSON por medición junto a la
base de datos (`formas/<medicion_id>.json`). La foto de referencia es la única imagen que
se guarda: solo de maquetas, solo en esta máquina, y nunca viaja dentro del JSON.

El esquema vive aquí y no en `app/schemas/`: es una extensión del contrato que documenta
`docs/formas.md` hasta que el dueño del contrato la incorpore.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, model_validator

from app.config import obtener_config
from app.schemas.comunes import FechaUTC, Identificador, Modelo, Texto
from app.services import almacen
from pulso.formas import (
    PUNTOS_MAXIMOS_POR_SEGUNDO,
    VERTICES_MAXIMOS,
    medidas_del_poligono,
)

# Tolerancias al comprobar que área, centroide y caja corresponden al polígono enviado.
TOLERANCIA_PX = 1.0
TOLERANCIA_AREA = 0.02
# Tamaño máximo de la foto de referencia (bytes del JPEG).
FOTO_MAXIMA_BYTES = 2_000_000
ZONAS_MAXIMAS = 64
PUNTOS_MAXIMOS_TRAYECTORIA = 6000

_ID_SEGURO = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
_JPEG = b"\xff\xd8\xff"

Coordenada = Annotated[float, Field(ge=0)]
ZonaId = Annotated[str, Field(pattern=r"^[a-z0-9-]{1,40}$")]


class Caja(Modelo):
    """Rectángulo que encierra el contorno, en pixeles enteros de la foto."""

    x: Annotated[int, Field(ge=0)]
    y: Annotated[int, Field(ge=0)]
    ancho: Annotated[int, Field(gt=0)]
    alto: Annotated[int, Field(gt=0)]


class Centroide(Modelo):
    x_px: Coordenada
    y_px: Coordenada


class Contorno(Modelo):
    """La forma de una zona sobre la foto de referencia."""

    zona_id: ZonaId
    tipo: Literal["piso", "referencia"]
    piso: Annotated[int, Field(ge=1)] | None = None  # `n` del piso; `null` en una referencia
    # Polígono cerrado: el último vértice se une con el primero, que no se repite.
    puntos_px: Annotated[list[tuple[Coordenada, Coordenada]], Field(min_length=3, max_length=VERTICES_MAXIMOS)]
    area_px2: Annotated[float, Field(gt=0)]
    centroide: Centroide
    caja: Caja
    # Cómo se obtuvo: `grabcut`, `umbral` o `rectangulo` en el respaldo; `modelo` si lo hizo otro.
    metodo: Literal["grabcut", "umbral", "rectangulo", "modelo"]

    @model_validator(mode="after")
    def _coherente(self):
        if (self.tipo == "piso") != (self.piso is not None):
            raise ValueError(f"{self.zona_id}: un piso lleva su número en «piso» y una referencia lleva null")
        try:
            area, (cx, cy), _ = medidas_del_poligono(self.puntos_px)
        except ValueError as error:
            raise ValueError(f"{self.zona_id}: {error}") from None
        if abs(area - self.area_px2) > max(1.0, TOLERANCIA_AREA * area):
            raise ValueError(f"{self.zona_id}: «area_px2» no es el área del polígono ({area:.1f} px²)")
        if abs(cx - self.centroide.x_px) > TOLERANCIA_PX or abs(cy - self.centroide.y_px) > TOLERANCIA_PX:
            raise ValueError(f"{self.zona_id}: «centroide» no es el centroide del polígono ({cx:.2f}, {cy:.2f})")
        xs = [p[0] for p in self.puntos_px]
        ys = [p[1] for p in self.puntos_px]
        c = self.caja
        if (
            min(xs) < c.x - TOLERANCIA_PX
            or max(xs) > c.x + c.ancho + TOLERANCIA_PX
            or min(ys) < c.y - TOLERANCIA_PX
            or max(ys) > c.y + c.alto + TOLERANCIA_PX
        ):
            raise ValueError(f"{self.zona_id}: el polígono se sale de su «caja»")
        return self


class Trayectoria(Modelo):
    """Por dónde pasó el centroide de una zona, submuestreado: para reproducirlo, no para calcular."""

    zona_id: ZonaId
    perdida: bool = False  # la zona perdió sus puntos: listas vacías
    t_s: Annotated[list[Annotated[float, Field(ge=0)]], Field(max_length=PUNTOS_MAXIMOS_TRAYECTORIA)]
    x_px: list[float]
    y_px: list[float]

    @model_validator(mode="after")
    def _submuestreada(self):
        if not (len(self.t_s) == len(self.x_px) == len(self.y_px)):
            raise ValueError(f"{self.zona_id}: «t_s», «x_px» y «y_px» deben tener el mismo largo")
        if self.perdida and self.t_s:
            raise ValueError(f"{self.zona_id}: una zona perdida no lleva trayectoria")
        if len(self.t_s) > 1:
            pasos = np.diff(np.asarray(self.t_s, float))
            if (pasos <= 0).any():
                raise ValueError(f"{self.zona_id}: «t_s» debe ir en orden creciente")
            # Tolerancia de 1 ms por el redondeo de los tiempos a tres decimales.
            if (pasos < 1.0 / PUNTOS_MAXIMOS_POR_SEGUNDO - 1.5e-3).any():
                raise ValueError(
                    f"{self.zona_id}: la trayectoria lleva más de {PUNTOS_MAXIMOS_POR_SEGUNDO:g} puntos por segundo; "
                    "envíela submuestreada (al menos 0.1 s entre puntos)"
                )
        return self


class FotoEntrada(Modelo):
    """La foto de referencia sobre la que van los contornos (sus medidas, no la imagen)."""

    ancho_px: Annotated[int, Field(gt=0, le=10000)]
    alto_px: Annotated[int, Field(gt=0, le=10000)]
    tomada_en: FechaUTC | None = None


class Foto(FotoEntrada):
    disponible: bool  # hay imagen guardada en esta máquina (solo maquetas)
    url: str | None  # `/api/mediciones/{id}/referencia.jpg` si está disponible


class _Formas(Modelo):
    medicion_id: Identificador
    # Quién hizo los contornos: `opencv-grabcut` (respaldo) o el nombre del modelo del nodo.
    modelo: Texto
    contornos: Annotated[list[Contorno], Field(min_length=1, max_length=ZONAS_MAXIMAS)]
    trayectorias: Annotated[list[Trayectoria], Field(max_length=ZONAS_MAXIMAS)] = Field(default_factory=list)


class FormasEntrada(_Formas):
    """Cuerpo de `PUT /api/nodo/formas`."""

    foto: FotoEntrada
    # JPEG en base64. Solo lo acepta la misma máquina y solo se guarda si el edificio es maqueta.
    referencia_jpg_base64: str | None = None

    @model_validator(mode="after")
    def _dentro_de_la_foto(self):
        ids = [c.zona_id for c in self.contornos]
        if len(set(ids)) != len(ids):
            raise ValueError("se repite un «zona_id»: cada zona lleva un contorno")
        for contorno in self.contornos:
            # El centro del último pixel es (ancho − 1, alto − 1); su borde llega a ancho y alto.
            if any(x > self.foto.ancho_px or y > self.foto.alto_px for x, y in contorno.puntos_px):
                raise ValueError(
                    f"{contorno.zona_id}: el contorno se sale de la foto de "
                    f"{self.foto.ancho_px} × {self.foto.alto_px} pixeles"
                )
        vistos = set()
        for trayectoria in self.trayectorias:
            if trayectoria.zona_id not in ids:
                raise ValueError(f"la trayectoria de «{trayectoria.zona_id}» no corresponde a ningún contorno")
            if trayectoria.zona_id in vistos:
                raise ValueError(f"se repite la trayectoria de «{trayectoria.zona_id}»")
            vistos.add(trayectoria.zona_id)
        return self


class Formas(_Formas):
    """`GET /api/mediciones/{id}/formas` y la respuesta de `PUT /api/nodo/formas`."""

    edificio_id: Identificador
    demo_data: bool  # el de la medición: una medición sintética lo lleva en verdadero
    guardada_en: FechaUTC
    foto: Foto


class FotoNoPermitida(ValueError):
    """La imagen enviada no es un JPEG válido o pasa del tamaño permitido."""


def _carpeta() -> Path:
    return obtener_config().ruta_bd_absoluta.parent / "formas"


def _ruta(medicion_id: str, extension: str) -> Path | None:
    # El id sale de la URL: solo letras, números y guiones, para que no pueda salir de la carpeta.
    if not _ID_SEGURO.match(medicion_id):
        return None
    return _carpeta() / f"{medicion_id}.{extension}"


def decodificar_foto(texto: str) -> bytes:
    """Los bytes del JPEG enviado en base64. Lanza `FotoNoPermitida` si no lo es."""
    try:
        datos = base64.b64decode(texto, validate=True)
    except (binascii.Error, ValueError):
        raise FotoNoPermitida("«referencia_jpg_base64» no es base64 válido") from None
    if not datos.startswith(_JPEG):
        raise FotoNoPermitida("«referencia_jpg_base64» no es una imagen JPEG")
    if len(datos) > FOTO_MAXIMA_BYTES:
        raise FotoNoPermitida(f"la foto de referencia pasa de {FOTO_MAXIMA_BYTES // 1_000_000} MB")
    return datos


def _con_foto(guardado: dict) -> dict:
    """Añade si la foto existe en esta máquina; no se guarda en el JSON porque puede borrarse."""
    medicion_id = guardado["medicion_id"]
    ruta = _ruta(medicion_id, "jpg")
    disponible = ruta is not None and ruta.is_file()
    foto = {
        **guardado["foto"],
        "disponible": disponible,
        "url": f"/api/mediciones/{medicion_id}/referencia.jpg" if disponible else None,
    }
    return {**guardado, "foto": foto}


def guardar(entrada: FormasEntrada, medicion: dict, edificio: dict, foto: bytes | None) -> dict:
    """Guarda las formas de la medición (reemplaza las anteriores) y devuelve lo guardado.

    `foto` son los bytes del JPEG ya decodificado, o None. Solo se escribe en disco si el
    edificio es una maqueta; para cualquier otro edificio se descarta y se borra la que hubiera.
    """
    ruta_json = _ruta(entrada.medicion_id, "json")
    ruta_jpg = _ruta(entrada.medicion_id, "jpg")
    if ruta_json is None or ruta_jpg is None:
        raise ValueError("identificador de medición no válido")
    cuerpo = entrada.model_dump(mode="json", exclude={"referencia_jpg_base64"})
    cuerpo.update(edificio_id=edificio["id"], demo_data=bool(medicion.get("demo_data")), guardada_en=almacen.ahora())
    ruta_json.parent.mkdir(parents=True, exist_ok=True)
    if foto is not None and edificio.get("es_maqueta") is True:
        ruta_jpg.write_bytes(foto)
    else:
        # Sin foto nueva (o edificio que no es maqueta) no queda una imagen vieja con contornos nuevos.
        ruta_jpg.unlink(missing_ok=True)
    ruta_json.write_text(json.dumps(cuerpo, ensure_ascii=False) + "\n", encoding="utf-8")
    return _con_foto(cuerpo)


def obtener(medicion_id: str) -> dict | None:
    ruta = _ruta(medicion_id, "json")
    if ruta is None or not ruta.is_file():
        return None
    try:
        return _con_foto(json.loads(ruta.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError):
        return None


def foto_de_referencia(medicion_id: str) -> bytes | None:
    """El JPEG guardado, solo si la medición es de una maqueta. None en cualquier otro caso."""
    ruta = _ruta(medicion_id, "jpg")
    if ruta is None or not ruta.is_file():
        return None
    medicion = almacen.obtener_medicion(medicion_id)
    edificio = almacen.obtener_edificio(medicion["edificio_id"]) if medicion else None
    if not edificio or edificio.get("es_maqueta") is not True:
        return None
    return ruta.read_bytes()
