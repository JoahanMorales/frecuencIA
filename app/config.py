"""Configuración de la aplicación: un solo lugar para lo que cambia entre máquinas.

Los valores salen de variables de entorno o del archivo `.env` de la raíz del repo
(ignorado por git). `.env.example` lista los nombres.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parent.parent


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=RAIZ / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Una variable vacía (como en .env.example recién copiado) cuenta como no definida.
        env_ignore_empty=True,
    )

    # DEMO_MODE: usa las respuestas grabadas (rotuladas) en vez de llamar a servicios externos.
    demo_mode: bool = False
    # NODO_LOCAL: el servidor corre el motor de medición en un hilo (rutas /api/nodo/...).
    nodo_local: bool = True
    # RUTA_BD: archivo SQLite; una ruta relativa se resuelve desde la raíz del repo.
    ruta_bd: Path = Path("datos") / "pulso.sqlite3"
    # MODELO_CLAUDE: el único lugar donde vive el id del modelo que redacta el informe.
    modelo_claude: str = "claude-opus-5-5"

    @property
    def ruta_bd_absoluta(self) -> Path:
        return self.ruta_bd if self.ruta_bd.is_absolute() else RAIZ / self.ruta_bd


@lru_cache
def obtener_config() -> Config:
    return Config()
