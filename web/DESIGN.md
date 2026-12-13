# DESIGN · Pulso Urbano

> Escrito por el design lock (PU-009) a partir de la dirección que eligió PU-003 sin humano presente: **R2 v1**
> (63.5/80, `.uak/design/rounds/R2/puntajes.md`; genoma en `.uak/design/rounds/R2/v1/genome.json`). Un humano la
> cambia con `bash .uak/bin/uak design pick R2 --k 1`. Cambios globales después del lock: `uak decision` humana.

## Direction
- Name: `Expediente técnico (PU-034, sobre R2 v1)` · Intent: `un centro de mando claro y sobrio donde cada edificio se lee como una pieza rotulada y medida antes y después; se lee como un documento técnico de gobierno, no como un cartel`
- The one memorable element: `los títulos y los números de orden en IBM Plex Serif sobre papel arena, con una sola raya guinda bajo la vista activa; todo lo demás es calmo: superficies blancas, una línea fina, esquinas casi rectas`
- References: `web/public/design-lock/refs/` (`usgs-mapa-sismos-1280.png`: lista de prioridad junto al mapa · `ssn-unam-sismicidad-1280.png` · `atlas-riesgos-cdmx-1280.png`; fuentes en `refs/FUENTES.md`)
- Rediseño del 13 dic 2026 (PU-034, pedido humano: «la fuente como se muestra y todo»). Qué cambió y por qué: Bebas Neue (solo mayúsculas, condensada) hacía que cada pantalla gritara como cartel y chocaba con Fira Sans; todo iba en peso 600; las vistas eran un control de píldoras lavanda, los estados y las insignias eran píldoras, cada bloque una tarjeta de radio 12. Ahora: una superfamilia (Plex Serif + Plex Sans), títulos en altas y bajas, pestañas de texto, etiquetas rectas, radios 4/6.

## Type
- Families: display `IBM Plex Serif` 600 (títulos de página, la marca y números de orden; nunca en mayúsculas sostenidas) · body `IBM Plex Sans` 400 / 500 / 600 (400 texto, 500 navegación y etiquetas, 600 títulos de sección, cifras y botones)
- Archivos locales en `web/public/fuentes/` (woff2, subconjunto latino), tomados de los paquetes `@fontsource/ibm-plex-serif` 5.3.1 y `@fontsource/ibm-plex-sans` 5.3.1. Licencia: SIL Open Font License 1.1 (`OFL-IBMPlexSerif.txt`, `OFL-IBMPlexSans.txt` en la misma carpeta). Sin Google Fonts ni CDN: la demo corre sin internet.
- Carga: `font-display: swap` con respaldos métricos (`Plex Sans Respaldo` sobre Arial, `Plex Serif Respaldo` sobre Georgia; `size-adjust` y `ascent/descent-override` medidos con fontTools) para que el texto no salte al llegar la fuente.
- Scale (px, 6 steps): `14 / 16 / 17 / 20 / 30 / 32` → tokens `--fs-nota` (origen, pie) · `--fs-ui` (controles, chips, leyenda) · `--fs-cuerpo` (texto) · `--fs-seccion` (título de sección y de gráfica) · `--fs-titulo` (título de página, serif; 26 a 390) · `--fs-cifra` (cifra de un `Stat`)
- Body: `17` px · line height `1.5` · títulos `1.15`-`1.25` · tabular figures for numbers: yes (clase `.num`, y toda celda de tabla)
- Proyector: ningún rótulo de gráfica por debajo de 16 px a 1280; los picos van a 18 px.

## Space and shape
- Spacing scale (px): `4 / 8 / 12 / 16 / 24 / 32` (`--sp-1` … `--sp-6`; use 3-4 steps per screen) · margen lateral `--margen` 24 (16 a 390)
- Radius family: `4 / 6 / 10` (`--radius-sm/md/lg`): controles y etiquetas 4, superficies 6. Nada es píldora salvo el número de un paso.
- Elevation: ninguna. Hairlines `1px var(--line)`; el borde de un control es `--line-strong` (3:1 o más).
- Content width `1200` px (flujo) · side panel `400` px (mapa) y `360` px (detalle)

## Color (tokens in the stack's tokens file: STACK.md `## UI paths`)
Todos en el bloque `PALETA` de `web/src/index.css` (`:root`): cambiar de paleta es editar solo ese bloque; ningún componente ni pantalla lleva un color literal. Contrastes medidos con la fórmula WCAG.
| Token | Value | Job |
|---|---|---|
| `--bg` | `#faf7f2` | page |
| `--surface` | `#ffffff` | the one container level |
| `--text` / `--text-2` | `#2a161c` / `#62524b` | body / secondary (`--text-2`: 6.9:1 sobre `--bg`, 6.2:1 sobre `--tint`, 7.4:1 sobre blanco) |
| `--accent` | `#9f2241` | the primary action and the brand moment, nothing else (guinda; 7.6:1 sobre blanco, 6.3:1 sobre `--tint`) |
| `--accent-ink` | `#ffffff` | text on the accent (7.6:1; 11.6:1 sobre `--accent-hover` `#691c32`) |
| `--ok` / `--warn` / `--bad` | `#17703d` / `#f0b400` / `#d0021b` | data states only (alias de `--estado-verde/amarillo/rojo`) |
| `--ok-ink` / `--warn-ink` / `--bad-ink` | `#ffffff` / `#2a161c` / `#ffffff` | text on each state color (6.1:1 / 9.1:1 / 5.7:1) |
Además: `--estado-gris` `#5f5a55` (blanco encima 6.8:1), `--tint` `#f3e9d8` (arena: franja del aviso, fondo del mapa, hover), `--line` `#e2d3b8`, `--coral` `#bc955c` (dorado; el token conserva su nombre: solo el trazo de la marca y el punto del aviso).
Tokens que agregó PU-034 por contraste: `--line-strong` `#8e7a5c` (borde de botón secundario, chip e insignia: 4.1:1 sobre blanco), `--serie-2` `#86662f` (segunda serie de una gráfica: el dorado oscurecido a 5.3:1; el dorado puro da 2.8:1 y no sirve como línea), `--focus` `#691c32` (anillo de foco de 2 px: 11.6:1; antes era el dorado, 2.8:1).
Paleta del 13 dic 2026 (decisión humana; valores de la rama `devin/mapa-video`): guinda y dorado, sustituye al morado y coral de R2 v1. No se usa escudo, logotipo ni nombre de ningún gobierno.
Límites de esta paleta, medidos: (1) el dorado sobre blanco da 2.8:1, así que nunca es texto ni fondo de texto blanco; texto sobre dorado solo en `--coral-ink` (6.2:1). (2) Guinda y rojo del semáforo se distinguen poco entre sí (1.3:1 de luminancia, tono vecino): por eso el guinda nunca va en puntos, rombos ni chips, y cada estado lleva forma y texto.
El semáforo (verde, amarillo, rojo y su gris) es solo para estados medidos: ningún otro elemento usa esos colores. Cada estado lleva además forma y texto: círculo verde «Sin cambio medible», triángulo amarillo «Revisar pronto», rombo rojo «Revisar primero», anillo gris «Sin línea base» / «Pendiente de medir tras el sismo» / «Medición no concluyente».
Disabled: `relleno --disabled #ddd5ca con texto --disabled-ink #5e544c (5.1:1; nunca el acento con opacidad)`

## Shell (owned by the design lock task)
- `AppShell` · `NavBar` (marca y las vistas como pestañas de texto: la activa en guinda con una raya de 3 px sobre el borde de la barra; 6 entries at most, the rest in a menu) · `PageHeader` · `PageLayout`
- `AppShell` pone siempre el `AvisoTamizaje` bajo la barra, como franja arena de lado a lado (no una caja flotante): ninguna pantalla lo quita. A 1280×720 la app ocupa el alto exacto y el panel lateral se desplaza por dentro.
- At 390 wide: `las vistas pasan a una fila completa bajo la marca (pestañas a todo lo ancho, de 44 px de alto); las columnas se apilan: héroe primero, panel después`
- Rutas por hash con `useRuta()` / `useHash()` de `web/src/lib/ui/ruta.ts`: `#/` landing · `#/mapa` · `#/edificio/:id` · `#/medicion` · `#/informe/:id`. Cada feature es `web/src/features/<nombre>/index.tsx` con `export default` (recibe `params`) y `export const ruta = "/mapa"`; `App.tsx` la encuentra sola. Mientras una feature no existe, su ruta muestra la pantalla bloqueada rotulada «Muestra de diseño · datos de ejemplo».

## Screens: one recipe and one hero each
| Screen | Recipe (skill `product-ui` §2) | Hero |
|---|---|---|
| Centro de mando (`#/mapa`, PU-020, wow) | `map + panel` | `el mapa de la CDMX con los edificios por estado (forma + color); panel: orden de inspección numerado` |
| Tomar pulso (`#/medicion`, PU-022) | `flow` | `el espectro con las curvas cruda y compensada y el pico rotulado en Hz` |
| Ficha del edificio (`#/edificio/:id`, PU-021) | `detail` | `la gráfica antes/después: espectro de la línea base contra el de la última medición` |
| Informe (`#/informe/:id`, PU-023) | `detail` | `el orden de inspección numerado; el aviso de tamizaje arriba, no al pie` |
| Landing (`#/`, PU-024) | `landing-story` | `la frase de la idea con una captura real del mapa` |

Pantallas bloqueadas (cópialas por receta, no el wow): `web/public/design-lock/screens/{mapa,medicion,ficha}-{1280,390}.png`, hechas con `web/src/lib/ui/muestras/` y siempre visibles en `#/muestra/mapa`, `#/muestra/medicion` y `#/muestra/ficha`.

## Kit (`web/src/lib/ui/`, importa desde `./lib/ui`)
`AppShell`, `NavBar`, `Marca`, `PageHeader`, `PageLayout` (`mapa-panel` · `detalle` · `flujo`), `Pasos`, `Boton` (`primario` · `secundario` · `fantasma`; un solo primario visible por vista), `Superficie`, `EncabezadoSeccion`, `Stat` (siempre con `origen`; `valor={null}` dice «no medido»), `InsigniaDato` (grabado, sintético, simulado, muestra), `ChipEstado`, `FormaEstado`/`FormaEstadoG`, `Leyenda`, `Grafica` (envoltura: título, series, ejes y origen de los datos), `AvisoTamizaje`. Tamaños `sm` y `md`.
El aspecto del kit vive en clases de `index.css` (capa `components`: `.boton`, `.superficie`, `.chip-estado`, `.page-header`…), no en estilos en línea: así tienen hover y foco, y una pantalla puede ajustar un caso con `style` o una utilidad.
- `Boton`: 44 px (`md`) y 36 px (`sm`), radio 4, texto 16/600. Primario relleno guinda; secundario blanco con borde `--line-strong` y texto `--text`; fantasma sin borde, texto `--text` en 500. `type="button"` por defecto.
- `ChipEstado`: etiqueta recta con borde neutro; el color va en la forma (o en todo el relleno con `relleno`). Siempre con su texto.
- `InsigniaDato`: etiqueta recta de borde punteado neutro; dice el origen del dato, no compite con el estado.
- `EncabezadoSeccion` `sm` (paneles): título de 17 px con una línea fina debajo. `md`: 20 px.
- `Pasos`: números en círculo unidos por una línea; el actual relleno guinda.
- `Grafica`: título 20/600, leyenda de series a 16 px, pie con una línea fina arriba. Series: `accent` guinda, `coral` → `--serie-2`, `texto` y `punteada` en `--text-2`.
- Tablas (`table`, `th`, `td` globales): encabezado de 14 px en `--text-2` con línea `--line-strong`, celdas de 16 px con cifras tabulares y línea fina; sin rayado cebra ni bordes verticales.
- Mapa: los controles y la atribución de Leaflet usan la tipografía y los tokens (reglas `.leaflet-*` en `index.css`).

## AI tells we refuse
- A colored side stripe on rows or cards · a card inside a card · a grid of equal boxes
- Purple-blue gradients, glass on every surface, emoji as icons, tracked-out uppercase eyebrows over every heading
- Three equal pricing or feature cards · every label in the same weight · `demo:`, `undefined` or raw IDs on screen
- Un número sin origen o un 0 donde no se midió (va «no medido») · un verde que significa «no medido» (va gris)
- Verde, amarillo o rojo fuera del semáforo · un color forzado en una demo («cambia de color», no «se pone en rojo»)
- Ruido de pixeles, edificios deformados, una ciudad inventada o animaciones que se leen como bandas (rechazados por el equipo, IDEA.md §0)
