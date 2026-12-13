# DESIGN · Pulso Urbano

> Escrito por el design lock (PU-009) a partir de la dirección que eligió PU-003 sin humano presente: **R2 v1**
> (63.5/80, `.uak/design/rounds/R2/puntajes.md`; genoma en `.uak/design/rounds/R2/v1/genome.json`). Un humano la
> cambia con `bash .uak/bin/uak design pick R2 --k 1`. Cambios globales después del lock: `uak decision` humana.

## Direction
- Name: `Lámina de espécimen (R2 v1)` · Intent: `un centro de mando claro y sobrio donde cada edificio se lee como una pieza rotulada y medida antes y después`
- The one memorable element: `el titular en Bebas Neue morado y la marca con su trazo coral de pulso; todo lo demás es calmo: superficies blancas sobre lavanda, una sola línea fina`
- References: `web/public/design-lock/refs/` (`usgs-mapa-sismos-1280.png`: lista de prioridad junto al mapa · `ssn-unam-sismicidad-1280.png` · `atlas-riesgos-cdmx-1280.png`; fuentes en `refs/FUENTES.md`)

## Type
- Families: display `Bebas Neue` (solo títulos de página, la marca y números de orden) · body `Fira Sans` 400/600
- Archivos locales en `web/public/fuentes/` (woff2, subconjunto latino), tomados de los paquetes `@fontsource/bebas-neue` 5.3.1 y `@fontsource/fira-sans` 5.3.1. Licencia: SIL Open Font License 1.1 (`OFL-BebasNeue.txt`, `OFL-FiraSans.txt` en la misma carpeta). Sin Google Fonts: la demo corre sin internet.
- Scale (px, ratio ≥ 1.25, 6 steps at most): `14 / 16 / 20 / 24 / 32 / 40`
- Body: `18` px · line height `1.5` · hero display `40` px (títulos de página) · tabular figures for numbers: yes (clase `.num`)
- Proyector: ningún rótulo de gráfica por debajo de 16 px a 1280; los picos van a 18 px.

## Space and shape
- Spacing scale (px): `4 / 8 / 12 / 16 / 24 / 32 / 48 / 64` (use 3-4 steps per screen)
- Radius family: `6 / 12 / 20` (`--radius-sm/md/lg`) · elevation: one level (`--shadow`, casi no se usa), hairlines `1px var(--line)`
- Content width `1200` px (flujo) · side panel `400` px (mapa) y `360` px (detalle)

## Color (tokens in the stack's tokens file: STACK.md `## UI paths`)
Todos en `web/src/index.css` (`:root`). Contrastes medidos con la fórmula WCAG.
| Token | Value | Job |
|---|---|---|
| `--bg` | `#faf7f2` | page |
| `--surface` | `#ffffff` | the one container level |
| `--text` / `--text-2` | `#2a161c` / `#62524b` | body / secondary (6.9:1 sobre `--bg`, 6.2:1 sobre `--tint`) |
| `--accent` | `#9f2241` | the primary action and the brand moment, nothing else (guinda Pantone 7420 C) |
| `--accent-ink` | `#ffffff` | text on the accent (7.6:1) |
| `--ok` / `--warn` / `--bad` | `#17703d` / `#f0b400` / `#d0021b` | data states only (alias de `--estado-verde/amarillo/rojo`) |
| `--ok-ink` / `--warn-ink` / `--bad-ink` | `#ffffff` / `#2a161c` / `#ffffff` | text on each state color (6.1:1 / 9.6:1 / 5.7:1) |
Además: `--estado-gris` `#5f5a55` (blanco encima 6.8:1), `--tint` `#f3e9d8` (arena: aviso, nav, fondo del mapa), `--line` `#e2d3b8`, `--coral` `#bc955c` (dorado Pantone 465 C; el token conserva su nombre: solo la marca, el foco del teclado y el punto del aviso; texto encima en `--coral-ink`, nunca blanco).
Paleta del 12 dic 2026 (la pidió devmoraless para la presentación): guinda y dorado del Manual de Identidad Institucional del Gobierno de la Ciudad de México 2024-2030; sustituye al morado y coral de R2 v1. El rojo del semáforo pasó a un rojo vivo para no confundirse con el guinda. No se usa el logotipo del gobierno.
Tema oscuro (12 dic 2026, lo pidió devmoraless): solo el centro de mando (`#/mapa`) pone `<html data-tema="oscuro">`; los tokens oscuros están en `web/src/index.css` (`:root[data-tema="oscuro"]`): grafito, `--accent` dorado `#c9a063` con texto oscuro encima, `--coral` guinda aclarado `#e0567c` y un semáforo más luminoso. Las demás pantallas siguen en claro.
El semáforo (verde, amarillo, rojo y su gris) es solo para estados medidos: ningún otro elemento usa esos colores. Cada estado lleva además forma y texto: círculo verde «Sin cambio medible», triángulo amarillo «Revisar pronto», rombo rojo «Revisar primero», anillo gris «Sin línea base» / «Pendiente de medir tras el sismo» / «Medición no concluyente».
Disabled: `relleno --disabled #cfc8dc con texto --disabled-ink #554b6c (nunca el acento con opacidad)`

## Shell (owned by the design lock task)
- `AppShell` · `NavBar` (marca, `segmented` for views, 6 entries at most, the rest in a menu) · `PageHeader` · `PageLayout`
- `AppShell` pone siempre el `AvisoTamizaje` bajo la barra: ninguna pantalla lo quita. A 1280×720 la app ocupa el alto exacto y el panel lateral se desplaza por dentro.
- At 390 wide: `la barra de vistas pasa a una fila completa bajo la marca (control segmentado a todo lo ancho, desplazable); las columnas se apilan: héroe primero, panel después`
- Rutas por hash con `useRuta()` / `useHash()` de `web/src/lib/ui/ruta.ts`: `#/` landing · `#/mapa` · `#/edificio/:id` · `#/medicion` · `#/informe/:id`. Cada feature es `web/src/features/<nombre>/index.tsx` con `export default` (recibe `params`) y `export const ruta = "/mapa"`; `App.tsx` la encuentra sola. Mientras una feature no existe, su ruta muestra la pantalla bloqueada rotulada «Muestra de diseño · datos de ejemplo».

## Screens: one recipe and one hero each
| Screen | Recipe (skill `product-ui` §2) | Hero |
|---|---|---|
| Centro de mando (`#/mapa`, PU-020, wow) | `map + panel` | `el mapa de la CDMX con los edificios por estado (forma + color); panel: orden de inspección numerado` |
| Tomar pulso (`#/medicion`, PU-022) | `flow` | `el espectro con las curvas cruda y compensada y el pico rotulado en Hz` |
| Ficha del edificio (`#/edificio/:id`, PU-021) | `detail` | `la gráfica antes/después: espectro de la línea base contra el de la última medición` |
| Informe (`#/informe/:id`, PU-023) | `detail` | `el orden de inspección numerado; el aviso de tamizaje arriba, no al pie` |
| Landing (`#/`, PU-024) | `landing-story` | `la frase de la idea con una captura real del mapa` |

Pantallas bloqueadas (cópialas por receta, no el wow): `web/public/design-lock/screens/{mapa,medicion,ficha}-{1280,390}.png`, hechas con `web/src/lib/ui/muestras/`.

## Kit (`web/src/lib/ui/`, importa desde `./lib/ui`)
`AppShell`, `NavBar`, `Marca`, `PageHeader`, `PageLayout` (`mapa-panel` · `detalle` · `flujo`), `Pasos`, `Boton` (`primario` · `secundario` · `fantasma`; un solo primario visible por vista), `Superficie`, `EncabezadoSeccion`, `Stat` (siempre con `origen`; `valor={null}` dice «no medido»), `InsigniaDato` (grabado, sintético, simulado, muestra), `ChipEstado`, `FormaEstado`/`FormaEstadoG`, `Leyenda`, `Grafica` (envoltura: título, series, ejes y origen de los datos), `AvisoTamizaje`. Tamaños `sm` y `md`.

## AI tells we refuse
- A colored side stripe on rows or cards · a card inside a card · a grid of equal boxes
- Purple-blue gradients, glass on every surface, emoji as icons, tracked-out uppercase eyebrows over every heading
- Three equal pricing or feature cards · every label in the same weight · `demo:`, `undefined` or raw IDs on screen
- Un número sin origen o un 0 donde no se midió (va «no medido») · un verde que significa «no medido» (va gris)
- Verde, amarillo o rojo fuera del semáforo · un color forzado en una demo («cambia de color», no «se pone en rojo»)
- Ruido de pixeles, edificios deformados, una ciudad inventada o animaciones que se leen como bandas (rechazados por el equipo, IDEA.md §0)
