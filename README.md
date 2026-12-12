# Pulso Urbano

*Le tomamos el pulso a los edificios.*

Tamizaje para priorizar inspecciones después de un sismo: una cámara mide cuánto bajó la frecuencia natural de una estructura respecto a su línea base y el centro de mando ordena qué revisar primero. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. La idea completa está en `IDEA.md`.

## Demo en un comando

```bash
uv run python scripts/demo.py
```

Comprueba las dependencias, construye la web si hace falta, arranca la app con el nodo local (`NODO_LOCAL=on`) y abre el navegador en el centro de mando (`#/mapa`). Igual en macOS, Linux y Windows. No necesita ninguna llave.

| Opción | Qué hace |
|---|---|
| `--comprobar` | Revisa dependencias, el motor, la cámara, los cuadros por segundo y la luz, y dice qué corregir |
| `--comprobar --sin-camara` | Lo mismo sin abrir la cámara (el motor se prueba con el video sintético) |
| `--archivo RUTA` | Plan B: mide con un video grabado; sus zonas se toman de `RUTA.zonas.json` (por ejemplo `torre.zonas.json` junto a `torre.mp4`) |
| `--reiniciar` | Deja la base limpia, solo con las maquetas |
| `--puerto N` · `--sin-navegador` | Otro puerto (8000 por defecto) · no abrir el navegador |

Montaje, los pasos de la demo, qué hacer si algo falla y cómo pasar al plan B en menos de 30 s: [`docs/demo/RUNBOOK.md`](docs/demo/RUNBOOK.md).

## Capturas

Pendientes: se tomarán de la demo real (torre, cámara y centro de mando) para no mostrar datos de prueba como si fueran de un edificio. Mientras tanto, `uv run python scripts/demo.py --reiniciar` muestra la aplicación tal como es.

## Estructura

| Carpeta | Qué es |
|---|---|
| `app/` | API FastAPI. `app/main.py` descubre solo cada `app/routers/<f>.py` y sirve `web/dist`. |
| `web/` | Centro de mando: Vite, React, TypeScript y Tailwind. Cada pantalla es `web/src/features/<f>/index.tsx`. |
| `pulso/` | Motor de medición (lo agregan otras tareas). No importa nada de `app/`. |

## Requisitos

- [uv](https://docs.astral.sh/uv/) (instala Python 3.12 por su cuenta)
- Node.js 22 o posterior

## Preparar

```bash
uv sync
npm --prefix web ci
```

La configuración es opcional: copia `.env.example` a `.env` y llena lo que necesites. Sin `.env` la aplicación arranca con los valores por defecto de `app/config.py`.

| Variable | Para qué |
|---|---|
| `DEMO_MODE` | `true` usa respuestas grabadas y rotuladas, sin servicios externos |
| `NODO_LOCAL` | `true` corre el motor de medición dentro del servidor |
| `RUTA_BD` | Archivo SQLite (por defecto `datos/pulso.sqlite3`) |
| `MODELO_CLAUDE` | Id del modelo que redacta el informe (por defecto el de `app/config.py`) |
| `ANTHROPIC_API_KEY` | Llave para la redacción del informe; sin ella sale de la plantilla fija |
| `FUENTE_ARCHIVO` | Ruta de un video grabado para el nodo local (plan B); `scripts/demo.py --archivo` la pone sola |

Nada de esto es obligatorio: sin `.env` y sin llaves la demo funciona completa, y el informe sale de la plantilla fija, rotulada.

## Correr

| Modo | Comando |
|---|---|
| Desarrollo | `uv run uvicorn app.main:app --reload --port 8000` y, en otra terminal, `npm --prefix web run dev` (abre el puerto 5173) |
| Demo, un solo proceso | `npm --prefix web run build` y luego `uv run uvicorn app.main:app --port 8000` (abre el puerto 8000) |

## Pruebas

```bash
bash .uak/bin/smoke
```

Corre todo en un comando: lint de diseño, `ruff`, `pytest`, instalación limpia de la web, lint, `vitest` y build. Por partes: `uv run pytest`, `npm --prefix web run test`, `npm --prefix web run lint`, `npm --prefix web run build`.

## Qué mediciones son reales

- **En vivo** (`origen: camara`): la cámara mide la torre frente al público.
- **Grabada** (`origen: archivo`): un video de una medición real anterior, procesado por la misma tubería. La pantalla dice «medición grabada el …».
- **Sintética** (`origen: sintetico`): el video generado de las pruebas. Siempre lleva `demo_data: true` y se rotula como demostración; nunca se presenta como un edificio real.
- Las cifras de ejemplo de `IDEA.md` (4.2 Hz, 3.4 Hz) son del caso sintético. La frecuencia de la torre real no se conoce hasta medirla.

## Límites

- Es **tamizaje para priorizar inspecciones**: no certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. El aviso se ve en todas las pantallas y en el informe.
- Los umbrales del semáforo son de demostración, sin calibrar con edificios reales.
- Se mide una maqueta a escala; llevarlo a edificios reales necesita validación con instrumentos.

## Licencias de datos

- Mapa: teselas © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), bajo la licencia ODbL; la atribución se muestra en el mapa.
- Contorno local de la CDMX (sin internet): límites de alcaldías de INEGI, Marco Geoestadístico 2020, vía Datos Abiertos CDMX (CC BY 4.0), simplificados.

## Despliegue

`Dockerfile` y `render.yaml` quedan escritos (una imagen: FastAPI sirve la API y el build de React). La demo corre en una laptop sin internet; nadie ha creado una cuenta de despliegue.
