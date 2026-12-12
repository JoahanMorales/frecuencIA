# Pulso Urbano

*Le tomamos el pulso a los edificios.*

Tamizaje para priorizar inspecciones después de un sismo: una cámara mide cuánto bajó la frecuencia natural de una estructura respecto a su línea base y el centro de mando ordena qué revisar primero. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. La idea completa está en `IDEA.md`.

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

## Despliegue

`Dockerfile` y `render.yaml` quedan escritos (una imagen: FastAPI sirve la API y el build de React). La demo corre en una laptop sin internet; nadie ha creado una cuenta de despliegue.
