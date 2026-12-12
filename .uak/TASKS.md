# TASKS · stateless backlog

State lives on the `claims` branch (`uak status`); this file holds only tasks. IDs are `PU-NNN`.
Priority is `P0/P1/P2`. Type is `setup/contract/spike/feature/bug/integration/demo/docs`. Check the graph with `uak graph`.

Lee `IDEA.md` completo antes de tu primera tarea: §5 (núcleo técnico y conclusiones), §6 (contrato) y §9 (alcance) mandan sobre cualquier suposición. La idea vive en https://github.com/devmoraless/base_conocimiento (`notas/`).
Reglas que valen para todas las tareas: interfaz y documentos en español, sin emojis; nada de hardware (Jetson, Arduino, servo); el código corre en macOS, Windows y Linux (`pathlib`, sin comandos solo de Unix); ninguna cifra, cita o URL inventada; el aviso de tamizaje no se quita de ninguna pantalla.

Format rules (the CLI parses them):
- `Depends on:` real IDs separated by commas, or `None`. It blocks the claim until they are INTEGRATED. Text in parentheses is ignored.
- `Uses contract:` soft dependency. It never blocks; it routes contract notices. Work against the mock.
- `Paths:` relative paths separated by commas; directories end in `/`. Reserve everything you will touch.
- `Verify:` one exact command that exits 0 when the task is done.
- `Estimate:` minutes or hours, used for the critical path.
- `Tests:` the behaviors as test names, separated by commas: the spec. `uak red ID` sees them fail first; `done` checks each exists. A task with nothing to test first: `Test-First: no (why)`.

## PU-001 · Esqueleto que corre: API, web y pruebas en un comando

- **Type:** setup
- **Priority:** P0
- **Estimate:** 40 min
- **Rubric / Spec:** C1 · `IDEA.md` §5 Arquitectura
- **Depends on:** None
- **Related:** PU-002, PU-004
- **Paths:** pyproject.toml, uv.lock, .python-version, app/__init__.py, app/main.py, app/config.py, app/routers/__init__.py, app/services/__init__.py, app/tests/__init__.py, app/tests/test_health.py, web/package.json, web/package-lock.json, web/index.html, web/vite.config.ts, web/tsconfig.json, web/tsconfig.app.json, web/tsconfig.node.json, web/eslint.config.js, web/src/main.tsx, web/src/App.tsx, web/src/index.css, web/src/vite-env.d.ts, web/src/lib/api.ts, .uak/bin/smoke-project, Dockerfile, .dockerignore, render.yaml, .env.example, README.md, .github/workflows/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Sigue `.uak/stacks/fastapi-react/STACK.md` (backend y frontend) tal cual; `app/main.py` descubre routers solo y sirve `web/dist`.
  - `pyproject.toml` trae de una vez todas las dependencias previsibles: fastapi, uvicorn[standard], pydantic-settings, httpx, tzdata, numpy, scipy, opencv-python-headless, anthropic; dev: pytest, ruff, httpx2, playwright. `testpaths = ["app/tests", "pulso/tests", "e2e"]` y no falla si una carpeta aún no existe.
  - No crea `app/schemas/`, `app/fixtures/` ni `pulso/` (son de PU-002, PU-004 y PU-007).
  - `app/config.py`: `DEMO_MODE`, `NODO_LOCAL`, `RUTA_BD`, `MODELO_CLAUDE` (un solo lugar para el id del modelo), leídos de `.env`; `.env.example` lista los nombres sin valores.
  - `web/package.json` incluye leaflet y sus tipos, una librería de gráficas ligera (uplot o recharts, la que pese menos) y lo necesario para probar componentes (vitest, jsdom, @testing-library/react), con el script `test`.
  - `bash .uak/bin/uak init-smoke --command "…"` con el smoke del stack, y `bash .uak/bin/uak deploy --write` deja Dockerfile y render.yaml (no se crea ninguna cuenta).
  - El workflow de CI corre el smoke en ubuntu y las pruebas de Python en windows-latest.
  - `bash .uak/bin/smoke` sale 0.
- **Tests:** health_responde_ok, config_lee_demo_mode_del_entorno
- **Verify:** `uv run pytest -q app/tests/test_health.py && npm --prefix web ci --no-audit --no-fund --loglevel=error && npm --prefix web run build`
- **Next step:** abre `.uak/stacks/fastapi-react/STACK.md` y ejecuta «Backend setup»

## PU-002 · Contrato de datos: esquemas, ejemplos y documento

- **Type:** contract
- **Priority:** P0
- **Estimate:** 35 min
- **Rubric / Spec:** C1 · `IDEA.md` §6
- **Depends on:** None
- **Related:** PU-001, PU-014, PU-019
- **Paths:** app/schemas/, app/fixtures/, app/tests/test_contrato.py, docs/CONTRATO.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Modelos pydantic v2 en `app/schemas/` para Edificio, Medicion (con `por_piso[]` y `espectro{frecuencias, cruda, compensada}`), EventoSismico, Estado, Referencia e Informe, y Zonas, con los campos, enumeraciones y convenciones exactas de `IDEA.md` §6 (unidades en el nombre, ISO 8601 UTC, `_pct` de 0 a 100 con un decimal, `incertidumbre_hz` a 1 sigma, `calidad` de 0 a 1).
  - `Estado.color` es uno de `gris`, `verde`, `amarillo`, `rojo`; `caida_pct` es `null` cuando no hay línea base, nunca 0. `origen` es `camara`, `archivo` o `sintetico`; una Medicion con `origen: sintetico` exige `demo_data: true`.
  - `docs/CONTRATO.md` lista cada ruta de `IDEA.md` §6 «Rutas» y los eventos SSE de `GET /api/stream` (`medicion`, `estado`, `evento`, `nodo_progreso`), cada uno con cuerpo, respuesta y un ejemplo JSON. `evento_id` de una medición lo asigna el servidor.
  - `app/fixtures/` trae un ejemplo válido por entidad (`medicion_sana.json` a 4.2 Hz, `medicion_danada.json` a 3.4 Hz, `medicion_rechazada.json`), todos con `origen: sintetico` y `demo_data: true`; son para pruebas, nunca se sirven como datos reales.
  - Antes de empujar un cambio posterior al contrato: `uak msg impact:PU-002 --kind contract "…"`.
- **Tests:** cada_fixture_valida_contra_su_esquema, medicion_rechaza_frecuencia_negativa, estado_sin_linea_base_tiene_caida_nula, medicion_exige_motivo_si_no_es_aceptada, medicion_sintetica_exige_demo_data
- **Verify:** `uv run --no-project --with pydantic --with pytest python -m pytest -q app/tests/test_contrato.py`
- **Next step:** crea `app/schemas/__init__.py` y `app/schemas/medicion.py`

## PU-003 · Rondas de diseño del landing sin humano: 8 variantes, una ronda criada y una elección registrada

- **Type:** feature
- **Priority:** P0
- **Estimate:** 75 min
- **Rubric / Spec:** C2 · `.uak/PROJECT.md` §Reglas de esta ejecución, regla 5
- **Depends on:** None
- **Related:** PU-009
- **Paths:** .uak/design/, web/public/design-lock/refs/
- **Freeze-Allowed:** no
- **Test-First:** no (rondas de diseño: se juzgan con capturas, no con pruebas)
- **Acceptance:**
  - Se ejecuta con `/uak-design-lock` pasos 1 a 4 y la skill `frontend-design`; cada variante se construye de verdad con `landing-story` (texto real de `IDEA.md`, sin cifras de §10 «por verificar»).
  - Ronda 1: `uak design round --screen landing --n 8`; `uak design shoot`. Ronda 2: criada de 4 a partir de las 2 mejores. Una ronda 3 (`--creativity 4`) solo si la ronda 2 salió parecida entre sí y quedan más de 5 h para el límite. Un agente por variante en paralelo: esta tarea está en el camino crítico.
  - En cada ronda el subagente `design-critic` puntúa todas las variantes en: legibilidad a 1280×720 en proyector, que se distinga con el logo tapado, que encaje con un centro de mando de Protección Civil, cero rasgos de interfaz genérica. Los puntajes quedan escritos en la carpeta de la ronda.
  - Ninguna variante usa lo que el equipo ya rechazó (`IDEA.md` §0); verde, amarillo y rojo solo en el semáforo.
  - La elección final y sus puntajes se registran con `uak decision PU-003 --option "R<k> v<i>" --why "…" --reversible yes --authorized yes --class scope` y `uak msg human` avisa cómo cambiarla (`uak design pick R<k>`).
- **Verify:** `ls .uak/design/rounds && bash .uak/bin/uak design report --all`
- **Next step:** `/uak-design-lock` y `bash .uak/bin/uak design round --screen landing --n 8` (primero sin `--yes`, anota el costo en la decisión)

## PU-004 · Motor: video sintético que se parece a la demo real y frecuencia por golpes con incertidumbre

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C3 · `IDEA.md` §5 pasos 4 a 6, validación sintética
- **Depends on:** None
- **Related:** PU-010, PU-011
- **Paths:** pulso/__init__.py, pulso/config.py, pulso/sintetico.py, pulso/espectro.py, pulso/tests/__init__.py, pulso/tests/test_sintetico.py, pulso/tests/test_espectro.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `pulso/sintetico.py`: genera cuadros (arreglos NumPy en escala de grises) de una torre de N pisos con marcas con textura que el flujo óptico pueda seguir. La torre responde a una lista de golpes con **oscilación libre amortiguada** a `f_edificio` (amortiguamiento configurable de 2 a 8 %, amplitud de 0.2 a 2 pixeles). Cámara con traslación y rotación de amplitud mayor, en dos modos: senoidal a `f_camara` y aleatorio de baja frecuencia. Tiempos de cuadro irregulares, cuadros perdidos, ruido y cambio de brillo configurables. Tres o más zonas de referencia fijas. Devuelve también la verdad (zonas, frecuencias, instantes de los golpes). Puede escribir un `.mp4` y su CSV de tiempos.
  - `pulso/espectro.py`: `detectar_golpes(senal, tiempos)` encuentra el inicio de cada golpe por umbral de amplitud; `estimar_f_golpe(...)` analiza desde 0.1 s después del golpe el tramo del 80 % al 20 % del pico (remuestreo a rejilla uniforme, sin tendencia, ventana, FFT con relleno de ceros, pico interpolado sobre la magnitud logarítmica o ajuste de senoide amortiguada); `estimar_f0(series, tiempos, banda, f_base_hz=None)` suma los espectros de potencia normalizados de las series, devuelve `f0_hz` (mediana entre golpes), `incertidumbre_hz` (desviación estándar entre golpes, piso de 0.02), `golpes_validos`, `calidad` de 0 a 1 y el espectro.
  - Con `f_base_hz`, la búsqueda se limita a 0.5·f_base … 1.15·f_base y la calidad marca si el pico global cae fuera. La banda nunca pasa de la mitad de los cuadros por segundo reales.
  - Cinco golpes a 4.2 Hz con amortiguamiento de 5 % a 30 cuadros por segundo, con ruido y tiempos irregulares, se recuperan con error ≤ 0.05 Hz.
  - Menos de 3 golpes válidos o menos de 4 ciclos útiles: la función lo dice (`golpes_validos`, calidad baja); con ruido puro no inventa un pico.
  - Los umbrales (golpes mínimos, ciclos mínimos, calidad mínima, piso de incertidumbre, cuadros por segundo mínimos) viven en `pulso/config.py`. `pulso/` no importa nada de `app/`.
- **Tests:** recupera_4_2_hz_de_cinco_golpes_amortiguados, recupera_la_frecuencia_con_tiempos_irregulares_y_cuadros_perdidos, la_incertidumbre_es_la_dispersion_entre_golpes, ruido_puro_no_da_golpes_validos, la_busqueda_respeta_el_rango_de_la_linea_base, la_banda_no_pasa_de_nyquist, el_video_sintetico_trae_la_verdad_de_zonas_golpes_y_frecuencias
- **Verify:** `uv run --no-project --with numpy --with scipy --with opencv-python-headless --with pytest python -m pytest -q pulso/tests/test_sintetico.py pulso/tests/test_espectro.py`
- **Next step:** escribe `pulso/tests/test_espectro.py` con cinco senoides amortiguadas de 4.2 Hz y `bash .uak/bin/uak red PU-004`

## PU-005 · Hechos citables verificados con su fuente

- **Type:** spike
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `IDEA.md` §10
- **Depends on:** None
- **Related:** PU-024, PU-027
- **Paths:** docs/HECHOS.md
- **Freeze-Allowed:** yes
- **Test-First:** no (investigación documental)
- **Acceptance:**
  - Para cada punto de «Por verificar» de `IDEA.md` §10: el dato exacto, la URL de una fuente primaria u oficial que el agente abrió y leyó, y la fecha de consulta; o la palabra «retirado» si no se pudo confirmar. Nada se completa de memoria.
  - Incluye las referencias académicas de medición de vibraciones por video (autores, año, título, enlace que abre) y una fuente de que la caída de frecuencia natural indica pérdida de rigidez.
  - Copia los hechos ya verificados de `IDEA.md` §10 con sus URL y comprueba que abren.
  - Termina con una lista «Se puede decir en el pitch» y otra «No decir».
- **Verify:** `test -s docs/HECHOS.md && grep -q "No decir" docs/HECHOS.md`
- **Next step:** abre las fuentes de `notas/fuentes-sismicas.md` de la base de conocimiento

## PU-006 · Mapa base de la CDMX que funciona sin internet

- **Type:** spike
- **Priority:** P0
- **Estimate:** 40 min
- **Rubric / Spec:** C1 · `IDEA.md` §7 Mapa base
- **Depends on:** None
- **Related:** PU-020
- **Paths:** web/public/mapa/, docs/spikes/mapa.md
- **Freeze-Allowed:** no
- **Test-First:** no (spike de datos; su salida es un archivo que se valida con el Verify)
- **Acceptance:**
  - `web/public/mapa/cdmx.geojson`: contorno de la ciudad y sus 16 alcaldías, simplificado a menos de 400 KB, de una fuente abierta cuya licencia se cita en `docs/spikes/mapa.md` (con URL y texto de atribución).
  - `docs/spikes/mapa.md` dice cómo dibujarlo en Leaflet como capa de respaldo cuando las teselas de OpenStreetMap no cargan, el encuadre inicial (centro y zoom) y la atribución que debe verse en pantalla.
  - Si ninguna fuente con licencia clara está disponible, el archivo no se inventa: se deja el contorno aproximado dibujado a mano, rotulado como aproximado, y se avisa con `uak msg human`.
- **Verify:** `uv run --no-project python -c "import json,pathlib;d=json.loads(pathlib.Path('web/public/mapa/cdmx.geojson').read_text(encoding='utf-8'));assert d['features'];assert pathlib.Path('docs/spikes/mapa.md').stat().st_size>0"`
- **Next step:** busca los límites de alcaldías en el portal de datos abiertos de la CDMX y revisa su licencia

## PU-007 · Fuente de cuadros: cámara o archivo, con marcas de tiempo reales

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `IDEA.md` §5 paso 2
- **Depends on:** None
- **Related:** PU-011, PU-013
- **Paths:** pulso/captura.py, pulso/tests/test_captura.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `abrir_fuente(camara=N | archivo=RUTA)` entrega `(cuadro_gris, t_segundos)`; en cámara usa el reloj monótono tomado en un hilo de captura dedicado al recibir cada cuadro; en archivo usa el CSV de tiempos que esté junto al video si existe, si no el tiempo de presentación del contenedor y, si viene en cero, cuadros por segundo nominales (y lo declara).
  - Elige el backend de OpenCV por sistema (AVFoundation en macOS, DirectShow o MSMF en Windows, V4L2 en Linux) y reporta `fps_real` y `jitter_ms` medidos, no nominales. `grabar(ruta)` guarda el video y su CSV de tiempos para el plan B.
  - Si la cámara no abre, entrega menos de 25 cuadros por segundo o deja huecos mayores de 100 ms, lanza un error con mensaje en español que dice qué hacer (más luz, cerrar otra app que usa la cámara, bajar resolución).
  - Las pruebas usan un `.mp4` temporal escrito con OpenCV; ninguna prueba necesita una cámara física.
  - No importa nada de `app/` ni de otros módulos de `pulso/` que aún no existan.
- **Tests:** lee_un_archivo_y_entrega_tiempos_crecientes, el_csv_de_tiempos_manda_sobre_el_contenedor, reporta_fps_real_y_jitter_medidos, error_claro_si_el_archivo_no_existe, error_claro_si_fps_menor_a_25
- **Verify:** `uv run --no-project --with numpy --with opencv-python-headless --with pytest python -m pytest -q pulso/tests/test_captura.py`
- **Next step:** escribe `pulso/tests/test_captura.py` con un video temporal de 60 cuadros

## PU-008 · Semáforo y orden de inspección, deterministas

- **Type:** feature
- **Priority:** P0
- **Estimate:** 35 min
- **Rubric / Spec:** C3 · `IDEA.md` §5 paso 6
- **Depends on:** None
- **Uses contract:** PU-002
- **Related:** PU-014, PU-016
- **Paths:** app/services/semaforo.py, app/tests/test_semaforo.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `clasificar(f_base_hz, inc_base_hz, f_actual_hz, inc_actual_hz, pendiente_tras_sismo=False)` aplica las seis reglas de `IDEA.md` §5 paso 7 **en ese orden** y devuelve color, `caida_pct`, `u_pct`, texto y nota. `f_actual_hz` es siempre la última medición aceptada: una rechazada no llega aquí y no cambia el color.
  - Casos que deben salir así: sin línea base → gris «Sin línea base»; evento abierto sin medición posterior → gris «Pendiente de medir tras el sismo»; `u_pct` > 5 → gris «Medición no concluyente» (una caída de 12 % medida con ± 15 % no es verde); `caida_pct − u_pct` > 15 → rojo; `caida_pct` ≥ 5 y mayor que `u_pct` → amarillo; el resto verde «Sin cambio medible».
  - `caida_pct` < −5 → verde con la nota «la frecuencia subió; revisar la línea base».
  - Umbrales como constantes con nombre en un solo lugar, con el comentario «umbrales de demostración, sin calibrar».
  - `ordenar(estados)` pone rojo antes que amarillo, mayor caída primero y, en empate, hospital, escuela, vivienda, otro. Gris y verde no entran en la lista de inspección.
  - Solo usa tipos básicos de Python (sin importar `app/schemas/`), para poder probarse sola; PU-014 la conecta con los esquemas.
- **Tests:** sin_linea_base_es_gris_con_caida_nula, pendiente_tras_sismo_es_gris_aunque_antes_fuera_verde, incertidumbre_mayor_a_5_por_ciento_es_no_concluyente, caida_de_19_por_ciento_es_rojo, caida_de_8_por_ciento_es_amarillo, caida_de_2_por_ciento_es_verde, frecuencia_que_sube_es_verde_con_nota, el_orden_pone_rojo_antes_y_desempata_por_uso
- **Verify:** `uv run --no-project --with pytest python -m pytest -q app/tests/test_semaforo.py`
- **Next step:** escribe `app/tests/test_semaforo.py` con los seis casos

## PU-009 · Design lock: tokens, kit de interfaz, armazón con rutas y tres pantallas bloqueadas

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C2 · `/uak-design-lock` pasos 5 y 6
- **Depends on:** PU-001
- **Uses contract:** PU-003
- **Related:** PU-020, PU-021, PU-022, PU-023, PU-024
- **Paths:** web/DESIGN.md, web/src/index.css, web/src/lib/ui/, web/src/App.tsx, web/public/design-lock/screens/, web/public/fuentes/
- **Freeze-Allowed:** no
- **Test-First:** no (design lock: se verifica con capturas y `design-critic`)
- **Acceptance:**
  - Las tipografías van como archivos locales (woff2 con licencia abierta, citada en `web/DESIGN.md`) en `web/public/fuentes/` y `@font-face` en `web/src/index.css`: la demo corre sin internet y `web/package.json` es de PU-001, no se toca.
  - No se empieza hasta que PU-003 haya entregado y registrado su decisión; sus rondas se leen de su rama (`git show origin/feat/pu-003:…`) si aún no está integrada.
  - Parte de la variante que eligió PU-003 (su genoma llena `web/DESIGN.md`, todos los campos). No se elige otra dirección aquí.
  - `web/DESIGN.md` trae la tabla pantalla → receta → héroe para: mapa (map + panel), ficha (detail), medición (flow), informe (detail), landing; y los colores del semáforo como tokens propios (`--estado-gris`, `--estado-verde`, `--estado-amarillo`, `--estado-rojo`) con contraste AA y un segundo canal además del color (texto o forma), para daltonismo y proyector.
  - Kit en `web/src/lib/ui/`: AppShell, NavBar, PageHeader, PageLayout por receta, botón, superficie, chip de estado (con texto), stat con origen del número, leyenda, envoltura de gráfica y un componente fijo `AvisoTamizaje` que el armazón muestra en todas las pantallas.
  - `web/src/App.tsx` da rutas por hash y un ayudante `useRuta()` en `web/src/lib/ui/`: `#/` landing, `#/mapa`, `#/edificio/:id`, `#/medicion`, `#/informe/:id`. Cada feature exporta `ruta` y `default`.
  - Tres pantallas bloqueadas capturadas a 1280 y 390 en `web/public/design-lock/screens/`: mapa (wow), medición (flujo), ficha (detalle); `design-critic` da SHIP.
  - `uak decision PU-009 --option "Direction <n>" …` registrada.
- **Verify:** `test -s web/DESIGN.md && ls web/public/design-lock/screens/*-1280.png && bash .uak/bin/uak lint && npm --prefix web run build`
- **Next step:** lee la decisión de PU-003 (`uak status --task PU-003`) y copia `.uak/templates/DESIGN.template.md` a `web/DESIGN.md`

## PU-010 · Motor: seguimiento por zonas y compensación del movimiento de la cámara

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C3 · `IDEA.md` §5 pasos 1 y 3
- **Depends on:** PU-004
- **Related:** PU-011
- **Paths:** pulso/seguimiento.py, pulso/compensacion.py, pulso/tests/test_seguimiento.py, pulso/tests/test_compensacion.py
- **Reads:** pulso/sintetico.py, pulso/espectro.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `seguir(cuadros, zonas)`: Lucas-Kanade piramidal subpixel sobre buenos puntos dentro de cada zona (rectángulos `x, y, ancho, alto` en pixeles); devuelve los puntos de cada zona por cuadro, el desplazamiento horizontal por zona y cuántos puntos sobrevivieron. Una zona que pierde más de 30 % de sus puntos se marca como perdida con su motivo.
  - `compensar(...)`: por cuadro ajusta una transformación de similitud (traslación y rotación) por mínimos cuadrados robustos sobre todos los puntos de referencia, no sobre medianas, la aplica a los pisos y devuelve también el residuo del ajuste; después `relativo_entre_pisos` resta cada piso contra el de abajo y el primero contra la base. Punto de partida: el código de compensación del equipo en el historial de la base de conocimiento (commit `38f6cf3` de `devmoraless/base_conocimiento`).
  - Con el video sintético de PU-004 (edificio a 4.2 Hz con golpes, cámara senoidal a 1.3 Hz con mayor amplitud): la señal cruda del último piso da su pico en 1.3 ± 0.1 Hz y la compensada en 4.2 ± 0.05 Hz. Con cámara de movimiento aleatorio de baja frecuencia y con una rotación pura, la compensada conserva 4.2 ± 0.05 Hz.
  - Con menos de tres zonas de referencia la compensación se niega con un mensaje claro; no devuelve la señal cruda como si fuera compensada.
- **Tests:** la_senal_cruda_marca_la_frecuencia_de_la_camara, la_compensada_recupera_4_2_hz, la_compensada_aguanta_movimiento_aleatorio_de_camara, una_rotacion_de_camara_no_deja_residuo_en_el_movimiento_relativo, zona_sin_textura_se_marca_perdida, sin_tres_referencias_no_compensa
- **Verify:** `uv run --no-project --with numpy --with scipy --with opencv-python-headless --with pytest python -m pytest -q pulso/tests/test_seguimiento.py pulso/tests/test_compensacion.py`
- **Next step:** genera el video sintético y escribe `la_senal_cruda_marca_la_frecuencia_de_la_camara`

## PU-011 · Motor: de un video a una medición completa con calidad y motivo de rechazo

- **Type:** feature
- **Priority:** P0
- **Estimate:** 50 min
- **Rubric / Spec:** C1 · `IDEA.md` §5 pasos 1 a 5
- **Depends on:** PU-001, PU-007, PU-010
- **Uses contract:** PU-002
- **Related:** PU-012, PU-013
- **Paths:** pulso/medir.py, pulso/zonas.py, pulso/tests/test_medir.py
- **Reads:** pulso/captura.py, pulso/seguimiento.py, pulso/compensacion.py, pulso/espectro.py, docs/CONTRATO.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - `medir(fuente, zonas, duracion_s=20, banda=(0.5, 12), f_base_hz=None, al_progreso=None)` devuelve un diccionario con la forma exacta de Medicion en `docs/CONTRATO.md`: `f0_hz`, `incertidumbre_hz`, `calidad`, `golpes_validos`, `aceptada`, `motivo_rechazo`, `f0_cruda_hz`, `fps_real`, `jitter_ms`, `duracion_s`, `por_piso[]` = `{piso, f_hz, amplitud_px}`, `espectro` (reducido a 256 puntos o menos).
  - `f0_hz` sale de `pulso.espectro.estimar_f0` sobre las series relativas compensadas de todos los pisos; `f0_cruda_hz` del último piso sin compensar.
  - Rechaza, con motivo en español y qué hacer: menos de 3 golpes válidos, menos de 4 ciclos útiles, más de 30 % de puntos perdidos, residuo de referencias alto, menos de 25 cuadros por segundo o huecos mayores de 100 ms, pico poco prominente. **El movimiento de la cámara no es motivo de rechazo.**
  - `al_progreso` recibe cada pocos cuadros `{t_s, por_piso_px[], cruda_px, golpes_detectados, restante_s}`, para la vista en vivo.
  - `pulso/zonas.py` carga y guarda Zonas en JSON con la forma del contrato y las valida contra el tamaño del cuadro (al menos un piso y tres referencias).
  - Video sintético sano → 4.2 ± 0.05 Hz aceptada; «amarillo» → 3.9 ± 0.05 Hz; «rojo» → 3.4 ± 0.05 Hz (estos dos con `f_base_hz=4.2`); con la cámara moviéndose al azar, el sano sigue aceptado en 4.2 ± 0.05 Hz.
- **Tests:** video_sano_da_4_2_hz_aceptada, video_danado_da_3_4_hz_aceptada, video_amarillo_da_3_9_hz_aceptada, mover_la_camara_no_rechaza_la_medicion, un_solo_golpe_se_rechaza_con_motivo, el_resultado_tiene_los_campos_del_contrato, zonas_con_menos_de_tres_referencias_no_validan
- **Verify:** `uv run pytest -q pulso/tests/test_medir.py`
- **Next step:** escribe `video_sano_da_4_2_hz_aceptada` con `pulso.sintetico`

## PU-012 · Nodo de campo por línea de comandos: mide y envía solo números

- **Type:** feature
- **Priority:** P0
- **Estimate:** 40 min
- **Rubric / Spec:** C1 · `IDEA.md` §4 plan B, §5 privacidad
- **Depends on:** PU-001, PU-011
- **Uses contract:** PU-002, PU-014
- **Related:** PU-025
- **Paths:** pulso/nodo.py, pulso/__main__.py, pulso/tests/test_nodo.py
- **Reads:** pulso/medir.py, pulso/zonas.py, pulso/captura.py, docs/CONTRATO.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - `python -m pulso.nodo --edificio ID (--camara N | --archivo RUTA) [--zonas zonas.json] --api URL [--linea-base]` (con `--archivo`, las zonas se toman por defecto del JSON que está junto al video; antes de medir pide la línea base del edificio a la API para acotar la búsqueda) mide y hace `POST /api/mediciones`; con `--linea-base` además la fija. Imprime el resultado en una línea legible.
  - Con `--archivo` el campo `origen` es `archivo` y `tomada_en` es la fecha de grabación si el archivo la trae.
  - Lo que sale por la red son solo números: la prueba revisa que el cuerpo enviado no contiene cuadros ni imágenes.
  - Si la API no responde, guarda la medición en un archivo local y dice cómo reenviarla (`--reenviar`); no la pierde.
  - `python -m pulso.nodo --sintetico sano|danado` genera el video de prueba y lo mide, para ensayar sin cámara; la medición lleva `origen: sintetico` y `demo_data: true`.
- **Tests:** mide_un_archivo_y_envia_la_medicion, el_cuerpo_enviado_no_contiene_imagenes, guarda_local_si_la_api_no_responde, linea_base_llama_a_la_ruta_de_linea_base
- **Verify:** `uv run pytest -q pulso/tests/test_nodo.py`
- **Next step:** escribe `mide_un_archivo_y_envia_la_medicion` con un transporte falso de httpx

## PU-013 · Nodo local en la app: tomar el pulso desde el navegador

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C1 · `IDEA.md` §4 pasos 2, 3 y 5
- **Depends on:** PU-001, PU-011, PU-014
- **Uses contract:** PU-002
- **Related:** PU-022
- **Paths:** app/routers/nodo.py, app/services/nodo_local.py, app/tests/test_nodo_local.py
- **Reads:** pulso/medir.py, pulso/zonas.py, pulso/captura.py, app/services/almacen.py, app/services/bus.py, docs/CONTRATO.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Solo activo con `NODO_LOCAL=on`; apagado, las rutas responden 404 con un mensaje claro.
  - `GET /api/nodo/estado` (cámara disponible, `fps_real`, zonas guardadas, si hay una medición en curso); `GET /api/nodo/cuadro.jpg` entrega un cuadro actual para marcar zonas, solo a peticiones de la misma máquina y sin guardarlo; `PUT /api/nodo/zonas` valida y guarda; `POST /api/nodo/medir {edificio_id, duracion_s, como_linea_base}` arranca la medición en segundo plano (pasando la línea base del edificio como `f_base_hz`) y responde de inmediato.
  - Durante la medición publica `nodo_progreso` en el bus con la forma del contrato; al terminar guarda la Medicion por el almacén, que publica `medicion` y `estado`.
  - Una segunda petición mientras hay una medición en curso responde 409.
  - La fuente de cuadros se inyecta: las pruebas usan el video sintético, ninguna necesita cámara. `FUENTE_ARCHIVO` en el entorno hace que el nodo local use un video grabado (plan B) y la Medicion lo declara con `origen: archivo`.
- **Tests:** medir_con_fuente_sintetica_guarda_una_medicion_aceptada, publica_progreso_y_luego_medicion, segunda_medicion_simultanea_responde_409, apagado_responde_404, zonas_invalidas_responden_422
- **Verify:** `uv run pytest -q app/tests/test_nodo_local.py`
- **Next step:** escribe `medir_con_fuente_sintetica_guarda_una_medicion_aceptada`

## PU-014 · API de edificios y mediciones con almacén, línea base y estado

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C1 · `IDEA.md` §4 pasos 1 y 2, §6
- **Depends on:** PU-001, PU-002, PU-008
- **Related:** PU-015, PU-016, PU-017, PU-019
- **Paths:** app/services/almacen.py, app/services/bus.py, app/routers/edificios.py, app/routers/mediciones.py, app/datos/edificios.json, app/tests/test_edificios.py, app/tests/test_mediciones.py
- **Reads:** app/schemas/, app/services/semaforo.py, app/config.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `app/services/almacen.py`: SQLite de la biblioteca estándar en `RUTA_BD`, crea todas las tablas del contrato (edificios, mediciones, eventos, referencias, informes) para que las demás tareas no toquen el esquema; funciones por entidad. `app/services/bus.py`: publicar y suscribirse en memoria, seguro entre hilos.
  - `GET /api/edificios` devuelve cada edificio con su Estado calculado por `semaforo.clasificar` (línea base contra la última medición aceptada; con un evento abierto, solo cuentan las aceptadas posteriores a su inicio y, si no hay, `pendiente_tras_sismo`); `GET /api/edificios/{id}` añade el historial de mediciones; `POST /api/edificios` crea uno.
  - `POST /api/mediciones` valida contra el esquema, asigna `evento_id` con el evento abierto, guarda y publica `medicion` y `estado` en el bus; `POST /api/edificios/{id}/linea-base {medicion_id}` fija la línea base y solo acepta mediciones aceptadas.
  - Con la base vacía carga `app/datos/edificios.json`: las maquetas («Torre A · maqueta», «Torre B · maqueta», `es_maqueta: true`) ubicadas en un espacio abierto de la ciudad (una plaza), nunca sobre la huella de un edificio; ningún edificio real con nombre.
  - Un edificio sin línea base responde `color: gris` y `caida_pct: null`.
- **Tests:** edificio_sin_linea_base_esta_en_gris, medicion_danada_tras_linea_base_sana_lo_pone_en_rojo, una_medicion_rechazada_no_cambia_el_color, con_evento_abierto_y_sin_medir_esta_pendiente, no_se_fija_linea_base_con_medicion_rechazada, guardar_una_medicion_publica_en_el_bus, medicion_invalida_responde_422, la_base_vacia_carga_las_maquetas
- **Verify:** `uv run pytest -q app/tests/test_edificios.py app/tests/test_mediciones.py`
- **Next step:** escribe `edificio_sin_linea_base_esta_en_gris` con `TestClient` y una base temporal

## PU-015 · Eventos sísmicos, lista de prioridad y tiempo real por SSE

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C2 · `IDEA.md` §4 paso 3
- **Depends on:** PU-001, PU-014
- **Related:** PU-016, PU-020
- **Paths:** app/routers/eventos.py, app/routers/stream.py, app/tests/test_eventos.py, app/tests/test_stream.py
- **Reads:** app/services/almacen.py, app/services/bus.py, app/services/semaforo.py, app/schemas/
- **Freeze-Allowed:** no
- **Acceptance:**
  - `POST /api/eventos {nombre}` abre un evento (solo uno abierto a la vez), `POST /api/eventos/{id}/cerrar`, `GET /api/eventos`, `GET /api/eventos/abierto`.
  - `GET /api/eventos/{id}/prioridad` devuelve la lista de inspección con `semaforo.ordenar`, usando para cada edificio su línea base y su última medición aceptada tomada dentro del evento; los edificios sin medición en el evento aparecen aparte como «sin medir después del sismo».
  - `GET /api/stream` es SSE: reenvía `medicion`, `estado`, `evento` y `nodo_progreso` del bus, manda un latido cada 15 s y se reconecta sin duplicar.
  - Abrir o cerrar un evento publica `evento`.
- **Tests:** solo_un_evento_abierto_a_la_vez, la_prioridad_pone_primero_al_de_mayor_caida, edificio_sin_medicion_en_el_evento_sale_como_sin_medir, el_stream_entrega_una_medicion_publicada
- **Verify:** `uv run pytest -q app/tests/test_eventos.py app/tests/test_stream.py`
- **Next step:** escribe `solo_un_evento_abierto_a_la_vez`

## PU-016 · Informe para Protección Civil: cifras del cálculo, redacción con huecos

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C2, C3 · `IDEA.md` §4 paso 4, §5 «Claude no produce cifras», §7
- **Depends on:** PU-001, PU-014
- **Uses contract:** PU-015
- **Related:** PU-023
- **Paths:** app/services/informe.py, app/services/redaccion.py, app/routers/informe.py, app/tests/test_informe.py
- **Reads:** app/services/almacen.py, app/services/semaforo.py, app/schemas/, app/config.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `POST /api/eventos/{id}/informe` arma el orden de inspección con el cálculo (nunca con el modelo) y devuelve un Informe: `orden[]` con edificio, color, `caida_pct`, frecuencias antes y después con su incertidumbre, y `texto` en lenguaje llano; `GET /api/eventos/{id}/informe` devuelve el último.
  - `redaccion.py` define una interfaz con dos implementaciones: `RedaccionPlantilla` (texto fijo con huecos `{{…}}`) y `RedaccionClaude` (pide al modelo de `MODELO_CLAUDE` solo frases con los mismos huecos, salida estructurada validada contra un esquema). El programa llena los huecos. Si la frase del modelo trae un dígito fuera de un hueco, un hueco desconocido o no valida, se usa la plantilla.
  - Sin llave, sin red o con `DEMO_MODE=on` se usa la plantilla y `Informe.redaccion` dice `plantilla`; con Claude dice `claude`. Las pruebas usan un doble del cliente; ninguna llama a la red. Ningún agente pide ni lee la llave: si falta, deja `uak msg human "falta ANTHROPIC_API_KEY en .env"` y sigue.
  - Todo informe incluye `aviso_tamizaje` con el texto de `IDEA.md` §1 y nunca dice que un edificio es seguro, habitable o que va a colapsar.
  - Un evento sin mediciones devuelve un informe que lo dice, no uno vacío con ceros.
- **Tests:** el_orden_del_informe_sale_del_calculo, una_frase_del_modelo_con_cifras_propias_se_descarta, sin_llave_usa_plantilla_y_lo_declara, el_informe_siempre_trae_el_aviso_de_tamizaje, el_texto_no_afirma_que_un_edificio_es_seguro, evento_sin_mediciones_lo_dice
- **Verify:** `uv run pytest -q app/tests/test_informe.py`
- **Next step:** escribe `una_frase_del_modelo_con_cifras_propias_se_descarta` con un cliente falso

## PU-017 · Validación contra un acelerómetro: valor de referencia o CSV de phyphox

- **Type:** feature
- **Priority:** P2
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `IDEA.md` §4 paso 6
- **Depends on:** PU-001, PU-014
- **Related:** PU-021
- **Paths:** app/routers/referencias.py, app/services/referencias.py, app/tests/test_referencias.py
- **Reads:** app/services/almacen.py, app/schemas/, pulso/espectro.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `POST /api/edificios/{id}/referencias` acepta un valor (`instrumento`, `f0_hz`) o un CSV de aceleración (columnas de tiempo y aceleración, como exporta phyphox) y calcula su frecuencia con `pulso.espectro.estimar_f0`.
  - `GET /api/edificios/{id}/referencias` devuelve cada referencia junto con la medición por cámara más cercana en el tiempo, la diferencia en Hz y en %; si no hay medición cercana (más de 10 min), la comparación es `null` con «no medido».
  - Un CSV sin columnas reconocibles responde 422 con el motivo.
  - No lee ningún sensor: la lectura por Arduino es hardware y está fuera de alcance.
- **Tests:** un_csv_de_4_18_hz_se_compara_con_la_camara, sin_medicion_cercana_la_comparacion_es_nula, csv_sin_columnas_responde_422
- **Verify:** `uv run pytest -q app/tests/test_referencias.py`
- **Next step:** genera un CSV de prueba con una senoide de 4.18 Hz

## PU-018 · Simulacro de ciudad: edificios ficticios rotulados para mostrar la priorización a escala

- **Type:** feature
- **Priority:** P2
- **Estimate:** 45 min
- **Rubric / Spec:** C2, C4 · `IDEA.md` §5 «Ningún edificio real…»
- **Depends on:** PU-001, PU-014
- **Related:** PU-020
- **Paths:** app/routers/simulacro.py, app/services/simulacro.py, app/datos/simulacro.json, app/tests/test_simulacro.py
- **Reads:** app/services/almacen.py, app/schemas/
- **Freeze-Allowed:** no
- **Acceptance:**
  - `POST /api/simulacro/encender` carga unos 40 edificios ficticios (`demo_data: true`, nombres genéricos «Edificio simulado 07», en puntos de la ciudad que no coinciden con hospitales, escuelas ni inmuebles identificables, sin dirección) con línea base y una medición posterior (`origen: sintetico`, `demo_data: true`) generadas con semilla fija; `POST /api/simulacro/apagar` los quita todos. Apagado por defecto.
  - Las frecuencias base siguen la regla de `IDEA.md` §10 (periodo ≈ 0.1 s por piso) y la mayoría queda en verde.
  - Las maquetas reales nunca se tocan ni se marcan como simuladas; `GET /api/edificios?demo_data=false` las devuelve solas.
- **Tests:** encender_carga_edificios_todos_con_demo_data, apagar_no_borra_las_maquetas, ningun_edificio_simulado_tiene_direccion
- **Verify:** `uv run pytest -q app/tests/test_simulacro.py`
- **Next step:** escribe `apagar_no_borra_las_maquetas`

## PU-019 · Cliente web tipado: datos, tiempo real y dobles para pruebas

- **Type:** contract
- **Priority:** P0
- **Estimate:** 40 min
- **Rubric / Spec:** C1 · `docs/CONTRATO.md`
- **Depends on:** PU-001
- **Uses contract:** PU-002, PU-014, PU-015, PU-013, PU-016
- **Related:** PU-020, PU-021, PU-022, PU-023
- **Paths:** web/src/lib/datos/, web/vitest.config.ts
- **Reads:** docs/CONTRATO.md, web/src/lib/api.ts
- **Freeze-Allowed:** no
- **Acceptance:**
  - `web/src/lib/datos/tipos.ts` refleja `docs/CONTRATO.md` campo por campo.
  - Una función por ruta del contrato y ganchos de React: `useEdificios()`, `useEdificio(id)`, `useEventoAbierto()`, `usePrioridad(eventoId)`, `useInforme(eventoId)`, `useNodo()`; cada uno expone los cuatro estados: cargando, vacío, error y datos.
  - `useStream()` abre `GET /api/stream` una sola vez para toda la app, se reconecta solo y actualiza los ganchos al llegar `medicion`, `estado`, `evento` y `nodo_progreso`.
  - `web/src/lib/datos/dobles.ts` da respuestas de ejemplo a partir de `app/fixtures/` **solo para pruebas**; la app nunca las muestra como datos reales.
- **Tests:** un_evento_estado_del_stream_actualiza_el_edificio, error_de_red_se_expone_como_estado_de_error, lista_vacia_se_expone_como_vacio
- **Verify:** `npm --prefix web ci --no-audit --no-fund --loglevel=error && npm --prefix web run build && npx --prefix web vitest run --root web`
- **Next step:** copia los tipos de `docs/CONTRATO.md` a `web/src/lib/datos/tipos.ts`

## PU-020 · Pantalla del centro de mando: mapa con semáforo y lista de prioridad en vivo

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C1, C2 · `IDEA.md` §4 pasos 1 y 3 (wow)
- **Depends on:** PU-006, PU-009, PU-019
- **Uses contract:** PU-014, PU-015, PU-018
- **Related:** PU-021
- **Paths:** web/src/features/mapa/
- **Reads:** web/src/lib/datos/, web/src/lib/ui/, web/DESIGN.md, docs/spikes/mapa.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Recipe: map + panel · Hero: el mapa de la CDMX con los edificios coloreados por estado.
  - Mapa en Leaflet con teselas de OpenStreetMap y su atribución; si las teselas no cargan, se dibuja `web/public/mapa/cdmx.geojson` y la pantalla sigue sirviendo sin internet.
  - Cada edificio es un marcador con el color y la forma de su estado (chip del kit); el gris dice «Sin línea base». Clic abre `#/edificio/:id`.
  - Panel lateral con la lista de prioridad del evento abierto (orden, nombre, caída en %, texto del estado) y, aparte, los «sin medir después del sismo»; sin evento abierto muestra el resumen por color y el botón «Registrar sismo».
  - Con un evento abierto, los edificios aún sin medir se ven en gris «Pendiente de medir tras el sismo». Al llegar un `estado` por el stream, el marcador cambia de color y la lista se reordena sin recargar, con una transición que respeta `prefers-reduced-motion`.
  - Interruptor «Simulacro de ciudad»: apagado por defecto; encendido, cada elemento simulado dice «simulado» en el marcador y en la lista.
  - Todo visible a 1280×720 sin desplazarse, con el aviso de tamizaje dentro del cuadro; estados vacío, cargando y error.
  - `design-lint` pasa, capturas en `.uak-shots/PU-020/` y `design-critic` SHIP.
- **Tests:** un_estado_rojo_por_el_stream_mueve_el_edificio_al_primer_lugar, edificio_sin_linea_base_se_rotula_sin_linea_base, sin_teselas_se_dibuja_el_contorno_local, elementos_simulados_llevan_la_palabra_simulado
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/mapa`
- **Next step:** copia la pantalla bloqueada del mapa de `web/public/design-lock/screens/` y conéctala a `useEdificios()`

## PU-021 · Ficha del edificio: historial, antes y después, y validación

- **Type:** feature
- **Priority:** P0
- **Estimate:** 50 min
- **Rubric / Spec:** C2, C3 · `IDEA.md` §4 pasos 3 y 6
- **Depends on:** PU-009, PU-019
- **Uses contract:** PU-014, PU-017
- **Related:** PU-020, PU-022
- **Paths:** web/src/features/ficha/
- **Reads:** web/src/lib/datos/, web/src/lib/ui/, web/DESIGN.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Recipe: detail · Hero: la gráfica antes/después (espectro de la línea base contra el de la última medición, con los dos picos rotulados en Hz).
  - Muestra estado, frecuencia base y actual con su incertidumbre («4.20 ± 0.05 Hz»), caída en % con la leyenda «umbrales de demostración, sin calibrar», y el historial de todas las mediciones en el tiempo con la línea base como referencia; las rechazadas aparecen con su motivo, no se esconden.
  - Bloque «Validación»: cámara contra referencia con la diferencia en Hz y %; sin referencia dice «no medido».
  - Cada medición dice su origen («cámara en vivo» o «medición grabada el …») y cada número su procedencia en un texto de ayuda.
  - Se actualiza sola al llegar una `medicion` de ese edificio. Estados vacío, cargando y error. 1280×720 sin desplazarse en lo esencial.
  - `design-lint`, capturas en `.uak-shots/PU-021/` y `design-critic` SHIP.
- **Tests:** muestra_frecuencia_con_incertidumbre, medicion_rechazada_se_muestra_con_su_motivo, sin_referencia_la_validacion_dice_no_medido, una_medicion_grabada_dice_que_es_grabada
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/ficha`
- **Next step:** copia la pantalla bloqueada de detalle y conéctala a `useEdificio(id)`

## PU-022 · Pantalla «Tomar pulso»: zonas, vibración en vivo y señal cruda contra compensada

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C1, C3 · `IDEA.md` §4 pasos 2, 3 y 5
- **Depends on:** PU-009, PU-019
- **Uses contract:** PU-013
- **Related:** PU-021
- **Paths:** web/src/features/medicion/
- **Reads:** web/src/lib/datos/, web/src/lib/ui/, web/DESIGN.md, docs/CONTRATO.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Recipe: flow · Hero: el espectro con dos curvas, cruda y compensada, y el pico rotulado.
  - Paso 1, zonas: sobre un cuadro de `GET /api/nodo/cuadro.jpg` el operador dibuja un rectángulo por piso y al menos tres de referencia (la guía dice dónde: a ambos lados de la torre, a su misma distancia, fuera de la plataforma que se mueve); `GET /api/nodo/estado` avisa si faltan luz o cuadros por segundo; se guardan con `PUT /api/nodo/zonas` y se recuerdan.
  - Paso 2, medir: elige el edificio, la guía dice «dale cinco golpecitos y deja que oscile sola entre uno y otro» (vibración libre), botón «Tomar pulso» con cuenta regresiva de la ventana y contador de golpes detectados; durante la medición se ve la vibración de cada piso en vivo (`nodo_progreso`).
  - Paso 3, resultado: «4.20 ± 0.05 Hz», calidad, y las dos curvas; botones «Guardar como línea base» y «Ver en el mapa». Una medición rechazada muestra el motivo y cómo corregirlo, y no ofrece guardarla como línea base.
  - Si hay un evento abierto, la medición se asocia a él y la pantalla lo dice.
  - Sin nodo local o sin cámara: estado vacío que explica qué falta; nunca una gráfica de ejemplo.
  - Operable con teclado; `design-lint`, capturas en `.uak-shots/PU-022/` y `design-critic` SHIP.
- **Tests:** no_deja_medir_con_menos_de_tres_referencias, medicion_rechazada_muestra_motivo_y_no_ofrece_linea_base, el_progreso_del_nodo_dibuja_la_vibracion, sin_nodo_local_explica_que_falta
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/medicion`
- **Next step:** copia la pantalla bloqueada de flujo y conéctala a `useNodo()`

## PU-023 · Pantalla del informe para Protección Civil, lista para imprimir

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C2 · `IDEA.md` §4 paso 4
- **Depends on:** PU-009, PU-019
- **Uses contract:** PU-016
- **Related:** PU-020
- **Paths:** web/src/features/informe/
- **Reads:** web/src/lib/datos/, web/src/lib/ui/, web/DESIGN.md
- **Freeze-Allowed:** no
- **Acceptance:**
  - Recipe: detail · Hero: el orden de inspección numerado.
  - Botón «Generar informe» sobre el evento abierto o el último cerrado; muestra fecha, orden con color, caída, frecuencias antes y después con incertidumbre, y el texto; el aviso de tamizaje va arriba, no al pie.
  - Dice si la redacción es de Claude o por plantilla, qué mediciones eran grabadas o sintéticas, que los umbrales son de demostración y sin calibrar, y que el prototipo demuestra el principio en una estructura a escala (texto de `IDEA.md` §1).
  - Hoja de estilo de impresión: una página carta legible en blanco y negro (el estado también va en texto).
  - Estados: sin evento, generando, error y sin mediciones.
  - `design-lint`, capturas en `.uak-shots/PU-023/` y `design-critic` SHIP.
- **Tests:** el_aviso_de_tamizaje_aparece_antes_del_orden, declara_si_la_redaccion_es_por_plantilla, sin_evento_muestra_el_estado_vacio
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/informe`
- **Next step:** copia la pantalla bloqueada de detalle y conéctala a `useInforme(eventoId)`

## PU-024 · Landing: la idea en cinco segundos, con pantallas reales del producto

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C4 · skill `landing-story`
- **Depends on:** PU-005, PU-009, PU-020
- **Related:** PU-027
- **Paths:** web/src/features/landing/, web/public/landing/
- **Reads:** web/src/lib/ui/, web/DESIGN.md, docs/HECHOS.md, IDEA.md
- **Freeze-Allowed:** yes
- **Test-First:** no (página de contenido: se verifica con build, lint de diseño y capturas)
- **Acceptance:**
  - Recipe: landing · Hero: la frase de la idea con una captura real del mapa.
  - Reconstruye en la ruta `#/` la variante que ganó en PU-003 con `landing-story`: la línea de `IDEA.md` §1, un número con fuente tomado solo de la lista «Se puede decir en el pitch» de `docs/HECHOS.md`, el wow como captura real de la app, tres pasos (tomar el pulso, comparar tras el sismo, priorizar), los límites dichos con claridad y lo que se pide al gobierno (piloto en edificios públicos, acceso controlado a cámaras, validación con especialistas).
  - Sin emojis, sin cifras sin fuente, sin prometer que detecta daño con certeza.
  - Botón «Abrir el centro de mando» → `#/mapa`.
  - `design-lint`, capturas a 1280×720 y 390×844 en `.uak-shots/PU-024/` y `design-critic` SHIP.
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint`
- **Next step:** toma capturas reales de `#/mapa` con el servidor corriendo y guárdalas en `web/public/landing/`

## PU-025 · Prueba de punta a punta: del video al rojo en el mapa y al informe

- **Type:** integration
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `IDEA.md` §4 completo
- **Depends on:** PU-001, PU-012, PU-015, PU-016
- **Related:** PU-026
- **Paths:** e2e/__init__.py, e2e/test_punta_a_punta.py, e2e/conftest.py
- **Reads:** pulso/nodo.py, pulso/sintetico.py, app/main.py, docs/CONTRATO.md
- **Freeze-Allowed:** yes
- **Acceptance:**
  - Levanta la app real con una base temporal y recorre el flujo sin dobles en medio: video sintético sano → `pulso.nodo --archivo … --linea-base` → edificio en verde; abre un evento; al abrirlo el edificio queda en gris «Pendiente de medir tras el sismo»; video sintético dañado (3.4 Hz) → `pulso.nodo` → edificio en rojo y primero en la prioridad; genera el informe (redacción por plantilla) y revisa que sus cifras son las de las mediciones.
  - Un segundo caso con la cámara moviéndose más que el edificio comprueba que `f0_cruda_hz` ≈ 1.3 y `f0_hz` ≈ 4.2, y un caso «amarillo» (3.9 Hz) que da amarillo.
  - Un tercer caso manda una medición rechazada y comprueba que el edificio no cambia de color por ella.
  - Corre en menos de 90 s y también en Windows.
- **Tests:** de_video_sano_a_verde_y_de_video_danado_a_rojo, tras_abrir_el_evento_queda_pendiente_de_medir, la_medicion_compensada_ignora_el_movimiento_de_la_camara, una_medicion_rechazada_no_cambia_el_estado, el_informe_usa_las_cifras_de_las_mediciones
- **Verify:** `uv run pytest -q e2e/test_punta_a_punta.py`
- **Next step:** escribe `de_video_sano_a_verde_y_de_video_danado_a_rojo`

## PU-026 · La demo arranca con un comando y tiene su guía de operación

- **Type:** demo
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `.uak/PROJECT.md` regla 2
- **Depends on:** PU-001, PU-013, PU-020, PU-022
- **Related:** PU-028
- **Paths:** scripts/demo.py, docs/demo/RUNBOOK.md, README.md
- **Reads:** app/main.py, app/config.py, pulso/nodo.py
- **Freeze-Allowed:** yes
- **Test-First:** no (script de arranque y documentos; se verifica ejecutándolo)
- **Acceptance:**
  - `uv run python scripts/demo.py` (igual en macOS y Windows): comprueba dependencias, construye la web si hace falta, arranca la app con `NODO_LOCAL=on` y abre el navegador en `#/mapa`. `--archivo RUTA` usa un video grabado (plan B); `--reiniciar` deja la base limpia con las maquetas; `--comprobar` revisa cámara, cuadros por segundo y luz y dice qué corregir.
  - `docs/demo/RUNBOOK.md`: lista de montaje (cámara en tripié, fondo liso, luz de frente, marcas por piso, tres o más puntos de referencia a los lados de la torre y fuera de la plataforma que se mueve, exposición fija, línea base tomada el mismo día), los seis pasos de la demo con lo que se pulsa, qué hacer si algo falla en cada paso y cómo pasar al plan B en menos de 30 s.
  - `README.md`: qué es, capturas reales, cómo correrlo sin llaves, variables de `.env.example`, licencias de datos (OpenStreetMap), límites (tamizaje) y qué mediciones son reales.
  - `uv run python scripts/demo.py --comprobar --sin-camara` sale 0 en una máquina sin cámara.
- **Verify:** `uv run python scripts/demo.py --comprobar --sin-camara && test -s docs/demo/RUNBOOK.md`
- **Next step:** escribe `scripts/demo.py` con `argparse` y `subprocess`, sin comandos de shell

## PU-027 · Guion de la demo, respuestas a objeciones y propuesta al gobierno

- **Type:** docs
- **Priority:** P0
- **Estimate:** 50 min
- **Rubric / Spec:** C4 · base de conocimiento: `demo-guion`, `camara-tiembla`, `limites`, `propuesta-gobierno`
- **Depends on:** PU-005
- **Related:** PU-024, PU-026
- **Paths:** docs/demo/GUION.md, docs/demo/OBJECIONES.md, docs/demo/PROPUESTA.md
- **Reads:** docs/HECHOS.md, IDEA.md
- **Freeze-Allowed:** yes
- **Test-First:** no (documentos)
- **Acceptance:**
  - `GUION.md`: versión de 3 min y de 5 min, por tiempos, con lo que se dice y lo que se hace en pantalla en cada paso de `IDEA.md` §4; abre con el 19S y la analogía de la cuerda de guitarra; lenguaje para una audiencia de gobierno, no técnica. Dice «cambia de color», nunca promete «rojo»: el color es el medido; incluye qué decir si sale amarillo, si la torre colapsa o si no baja. Solo usa cifras de «Se puede decir en el pitch».
  - `OBJECIONES.md`: respuesta corta y honesta a cada una: ¿y si la cámara tiembla?, ¿funciona en un edificio real y no solo en una maqueta? (respuesta: no está demostrado aquí; la maqueta se excita a mano y un edificio real se mediría con vibración ambiental, mucho más pequeña; eso valida el piloto), ¿qué pasa de noche o con lluvia?, ¿y la compresión de las cámaras del C5?, ¿puede dar una falsa tranquilidad?, ¿y la privacidad?, ¿por qué 5 % y 15 %?, ¿quién responde si se equivoca?, ¿cuánto cuesta? (si no hay dato: «no lo hemos estimado»).
  - `PROPUESTA.md`: una página con el piloto (edificios públicos, acceso controlado a cámaras, validación contra instrumentación con especialistas), qué se mediría en el piloto y los límites.
  - Ningún documento dice que el sistema certifica seguridad, ni da cifras sin fuente.
- **Verify:** `test -s docs/demo/GUION.md && test -s docs/demo/OBJECIONES.md && test -s docs/demo/PROPUESTA.md`
- **Next step:** lee `docs/HECHOS.md` y las notas `demo-guion` y `camara-tiembla` de la base de conocimiento

## PU-028 · Recorrido de la demo en un navegador real y pulido final

- **Type:** integration
- **Priority:** P1
- **Estimate:** 60 min
- **Rubric / Spec:** C1, C2 · `.uak/modes/sprint.md` §A stunning frontend
- **Depends on:** PU-001, PU-021, PU-023, PU-025, PU-026
- **Related:** PU-024
- **Paths:** e2e/test_demo_navegador.py, docs/demo/capturas/
- **Reads:** web/src/features/, scripts/demo.py, docs/demo/RUNBOOK.md
- **Freeze-Allowed:** yes
- **Acceptance:**
  - Playwright (movimiento reducido, 1280×720) recorre los pasos 1 a 5 de `IDEA.md` §4 contra la app real con el nodo local alimentado por los videos sintéticos: gris → toma de línea base → verde → evento → medición dañada → rojo y primero en la lista → informe.
  - En cada paso comprueba que el aviso de tamizaje está dentro del cuadro y guarda una captura en `docs/demo/capturas/`.
  - Lo que falle en una pantalla se pide a su dueño con `uak followup ID --title "…"`; esta tarea no edita features ajenas.
  - Mide los segundos desde «Registrar sismo» hasta el rojo en el mapa y lo anota en `docs/demo/capturas/tiempos.md`.
- **Tests:** el_recorrido_completo_termina_en_rojo_con_informe, el_aviso_de_tamizaje_esta_visible_en_cada_paso
- **Verify:** `uv run pytest -q e2e/test_demo_navegador.py`
- **Next step:** `uv run playwright install chromium` y escribe el recorrido hasta el verde

## PU-029 · El motor acepta torres con amortiguamiento alto (hasta 8 %) sin perder honestidad

- **Type:** bug
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3 · hallazgo de la revisión de PU-004: con amortiguamiento de 6 % se acepta 9 de 20 mediciones y con 7 % o más ninguna
- **Depends on:** PU-004
- **Related:** PU-010, PU-011, PU-026
- **Paths:** pulso/config.py, pulso/espectro.py, pulso/tests/test_amortiguamiento.py
- **Freeze-Allowed:** yes
- **Acceptance:**
  - Causa: el tramo del 80 % al 20 % del pico dura 0.22/ζ ciclos, así que exigir 4 ciclos útiles rechaza toda torre con ζ mayor de 5.5 %. Una torre de palitos con pegamento a medio curar puede amortiguar más, y entonces la demo en vivo rechazaría todas las mediciones.
  - Cambio: el tramo de análisis pasa a ser del 90 % al 10 % del pico (0.35/ζ ciclos) y el mínimo de ciclos útiles por golpe pasa a 3, ambos como constantes con nombre en `pulso/config.py`. El tramo sigue siendo el mismo en la línea base y en las mediciones posteriores. Esta tarea sustituye en esos dos números a `IDEA.md` §5 pasos 4 y 6 (un humano actualizará el documento).
  - Con 20 semillas, 4.2 Hz, 5 golpes, ruido de 0.02 px: se aceptan al menos 19 de 20 mediciones con ζ de 0.02, 0.05, 0.06 y 0.08, todas con error ≤ 0.05 Hz, salvo que a ζ = 0.08 el error puede llegar a 0.08 Hz si la incertidumbre reportada lo cubre (error ≤ 2·incertidumbre).
  - No se relaja la honestidad: ruido blanco, caminata aleatoria y una senoide estable de cámara (1.3 Hz) siguen sin dar ninguna medición aceptada en 200 series por tipo, con y sin `f_base_hz=4.2`. El caso que la revisión encontró (2 de 200 senoides de 1.3 Hz dan una frecuencia falsa con `suficiente=True` y calidad menor de 0.5) queda cubierto: `estimar_f0` devuelve `suficiente=False` cuando la calidad es menor que `CALIDAD_MINIMA`.
  - Las 48 pruebas existentes de PU-004 siguen pasando sin tocar sus aserciones. Si alguna depende del tramo anterior, se reporta con `uak msg human`, no se edita.
  - La incertidumbre no puede salir menor al ensanchar el tramo de lo que la dispersión entre golpes justifica: una prueba compara la incertidumbre reportada con el error real sobre las 20 semillas.
- **Tests:** amortiguamiento_de_8_por_ciento_se_acepta_en_19_de_20, amortiguamiento_de_2_por_ciento_sigue_dando_error_menor_a_0_05, senoide_estable_de_camara_nunca_se_acepta, ruido_y_caminata_aleatoria_nunca_se_aceptan, la_incertidumbre_cubre_el_error_real
- **Verify:** `uv run --no-project --with numpy --with scipy --with opencv-python-headless --with pytest python -m pytest -q pulso/tests/`
- **Next step:** reproduce la tabla de la revisión con ζ = 0.06 y 0.08 antes de cambiar nada (scripts de referencia fuera del repo; escribe la prueba `amortiguamiento_de_8_por_ciento_se_acepta_en_19_de_20`)
