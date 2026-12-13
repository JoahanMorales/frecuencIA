# Backlog published on claims (uak plan)

Append-only; added to .uak/TASKS.md from main. Why: adding tasks never waits for a PR.

## PU-030 · La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial (follow-up of PU-021)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-021
- **Follow-up of:** PU-021
- **Paths:** web/src/features/ficha/
- **Freeze-Allowed:** no
- **Acceptance:**
  - La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/ficha`

## PU-031 · Con un sismo abierto, el resultado de Tomar pulso no ofrece «Guardar como línea base» como botón primario (un clic por error borra la comparación en plena demo) (follow-up of PU-022)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-022
- **Follow-up of:** PU-022
- **Paths:** web/src/features/medicion/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Con un sismo abierto, el resultado de Tomar pulso no ofrece «Guardar como línea base» como botón primario (un clic por error borra la comparación en plena demo)
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/medicion`

## PU-032 · Centro de mando: vista 3D de la ciudad en morado (edificios reales extruidos, cámara inclinada, estilo de la referencia que pidió cris) con respaldo al mapa actual (follow-up of PU-020)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-020
- **Follow-up of:** PU-020
- **Paths:** web/src/features/mapa/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Centro de mando: vista 3D de la ciudad en morado (edificios reales extruidos, cámara inclinada, estilo de la referencia que pidió cris) con respaldo al mapa actual
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/mapa`

## PU-033 · Landing nueva: rondas de diseño con semilla y reconstrucción del landing (follow-up of PU-024)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-024
- **Follow-up of:** PU-024
- **Paths:** web/src/features/landing/, web/public/landing/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Landing nueva: rondas de diseño con semilla y reconstrucción del landing
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint`

## PU-034 · Rediseño de toda la app: tipografía, tamaños y componentes sobre la dirección nueva (follow-up of PU-009)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-009
- **Follow-up of:** PU-009
- **Paths:** web/DESIGN.md, web/src/index.css, web/src/lib/ui/, web/src/App.tsx, web/public/design-lock/screens/, web/public/fuentes/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Rediseño de toda la app: tipografía, tamaños y componentes sobre la dirección nueva
- **Verify:** `test -s web/DESIGN.md && ls web/public/design-lock/screens/*-1280.png && bash .uak/bin/uak lint && npm --prefix web run build`
## PU-035 · El motor dice si la cámara vibró y decide: compensar, dejar igual o anular

- **Type:** feature
- **Priority:** P0
- **Estimate:** 90 min
- **Rubric / Spec:** C1, C3 · `IDEA.md` §5 (compensación de cámara)
- **Depends on:** PU-029
- **Paths:** pulso/veredicto.py, pulso/medir.py, pulso/config.py, pulso/tests/test_veredicto.py, app/schemas/medicion.py, app/fixtures/, docs/CONTRATO.md, app/tests/test_veredicto_contrato.py
- **Reads:** pulso/compensacion.py, pulso/seguimiento.py, pulso/espectro.py
- **Freeze-Allowed:** yes
- **Acceptance:** `medir()` añade a cada medición un bloque `camara` con: `movimiento_px` (RMS del movimiento de las zonas de referencia, horizontal), `rotacion_grados` (pico), `residuo_px` (lo que queda en las referencias tras compensar), `f_camara_hz` (pico del movimiento de la cámara o `null`), `decision` y `explicacion` en español., `decision` es una de tres, con umbrales con nombre en `pulso/config.py`: `quieta` (el movimiento de las referencias está por debajo del ruido: no se corrige nada), `compensada` (la cámara se movió y el residuo tras compensar es pequeño: se resta su movimiento) o `anulada` (el residuo tras compensar es grande, o la frecuencia de la cámara cae dentro de la banda de búsqueda de la torre y no se puede separar: la medición se rechaza con ese motivo)., Solo vibró la zona observada: con cámara quieta y torre vibrando, `decision` es `quieta` y la frecuencia sale con error ≤ 0.05 Hz., Vibraron las dos: con cámara a 1.3 Hz y torre a 4.2 Hz, `decision` es `compensada` y la frecuencia sale con error ≤ 0.05 Hz., No se puede separar: con la cámara vibrando a menos de 0.3 Hz de la frecuencia de la torre y amplitud comparable, `decision` es `anulada`, `aceptada` es `false` y el motivo lo dice en una frase que un operador entiende. Nunca se entrega una frecuencia en ese caso., Solo vibró la cámara (torre quieta): no se acepta ninguna medición en 200 series., El contrato (`docs/CONTRATO.md`, esquema y fixtures) gana el bloque `camara`; es opcional al leer mediciones antiguas, que siguen siendo válidas. Las pruebas existentes no cambian sus aserciones.
- **Tests:** camara_quieta_no_corrige_nada, camara_y_torre_vibran_se_compensa, camara_en_la_banda_de_la_torre_se_anula, solo_vibra_la_camara_no_se_acepta, medicion_antigua_sin_bloque_camara_sigue_valida
- **Verify:** `uv run pytest -q pulso/tests/ app/tests/test_veredicto_contrato.py`
- **Next step:** escribe `camara_en_la_banda_de_la_torre_se_anula` con el video sintético y mira qué devuelve hoy `medir()`

## PU-036 · Historial del día: todas las pruebas de un edificio y su deterioro acumulado

- **Type:** feature
- **Priority:** P0
- **Estimate:** 60 min
- **Rubric / Spec:** C1, C2 · varias pruebas el mismo día, de la primera a la actual
- **Depends on:** PU-030
- **Paths:** app/routers/historial.py, app/services/historial.py, app/tests/test_historial.py, docs/historial.md
- **Reads:** app/services/almacen.py, app/services/semaforo.py, app/schemas/
- **Freeze-Allowed:** yes
- **Acceptance:** `GET /api/edificios/{id}/historial` devuelve, de la más antigua a la más reciente, cada medición con: hora, `f0_hz`, `incertidumbre_hz`, `aceptada`, `motivo_rechazo`, `evento_id`, la caída contra la primera medición aceptada del edificio (`caida_desde_inicio_pct`), la caída contra la medición aceptada anterior (`caida_desde_anterior_pct`) y el estado del semáforo que resultó en ese momento, calculado con `app/services/semaforo.py` (no se duplica la regla)., Un resumen: primera y última frecuencia aceptada, caída total con su incertidumbre propagada, número de pruebas aceptadas y rechazadas, y cuántos eventos sísmicos hubo en medio., Las rechazadas aparecen en la serie, marcadas, y no cuentan para ninguna caída., Si la frecuencia sube más de 5 % respecto al inicio, el resumen lo dice con la misma nota del semáforo («la frecuencia subió; revisar la línea base»), no lo presenta como mejora estructural., Filtro `?desde=` y `?hasta=` (tiempo UTC). Sin mediciones: lista vacía y resumen `null`, 200., Ningún número lo inventa la capa web: todo sale de esta ruta, documentada en `docs/historial.md`.
- **Tests:** historial_ordena_y_calcula_caida_desde_el_inicio, las_rechazadas_no_cuentan_para_la_caida, una_subida_de_frecuencia_lleva_su_nota, sin_mediciones_devuelve_vacio
- **Verify:** `uv run pytest -q app/tests/test_historial.py`
- **Next step:** escribe `historial_ordena_y_calcula_caida_desde_el_inicio` con cuatro mediciones y un evento en medio

## PU-037 · Formas de lo que ve la cámara: contrato para la foto de referencia y los contornos, y prueba de qué modelo sirve

- **Type:** spike
- **Priority:** P0
- **Estimate:** 120 min
- **Rubric / Spec:** C1, C3 · el nodo guarda la forma y la posición exactas de lo que mide
- **Depends on:** PU-029
- **Paths:** pulso/formas.py, pulso/tests/test_formas.py, app/routers/formas.py, app/services/formas.py, app/tests/test_formas.py, docs/formas.md, docs/spikes/formas.md, scripts/probar_formas.py
- **Reads:** pulso/seguimiento.py, pulso/zonas.py, app/services/nodo_local.py
- **Freeze-Allowed:** yes
- **Acceptance:** Contrato que cualquier nodo (la laptop o la Jetson) cumple: antes de medir se toma una foto de referencia; por cada zona se guarda un contorno (polígono en pixeles de esa foto, con `zona_id`, `tipo` piso o referencia, área y centroide) y su caja. Durante la medición se guarda, por zona, la trayectoria submuestreada del centroide (como máximo 10 puntos por segundo) para poder reproducirla en pantalla. `PUT /api/nodo/formas` y `GET /api/mediciones/{id}/formas`, documentadas en `docs/formas.md`., La foto de referencia se guarda solo en la máquina del nodo, solo para maquetas (`es_maqueta: true`), y se entrega por `GET /api/mediciones/{id}/referencia.jpg` solo a la misma máquina. `docs/formas.md` escribe esta excepción a la regla «solo números» tal cual, y avisa al dueño del contrato. Para un edificio que no es maqueta la ruta responde 404 y no se guarda imagen., La frecuencia NO sale de los contornos: sale del seguimiento subpixel de puntos dentro de cada contorno. Una prueba mide el error de frecuencia usando solo el borde de la máscara contra el seguimiento de puntos, y el documento reporta los dos números., `docs/spikes/formas.md` compara, corriéndolos de verdad sobre el video sintético y sobre un video real de la torre si existe en `datos/`: (a) contornos con OpenCV a partir de las zonas dibujadas (GrabCut o umbral), (b) un modelo de segmentación de video (SAM 2 o el más reciente que se pueda instalar sin pagar ni crear cuentas) y (c) un seguidor de puntos denso (CoTracker). Por cada uno: si se instaló, tiempo por cuadro medido en esta máquina, memoria, error de frecuencia, y si es viable en una Jetson según su documentación oficial (con enlace). Lo que no se pudo correr se dice «no se corrió» con el error exacto; ningún número se estima., `pulso/formas.py` implementa la opción (a), sin dependencias nuevas, como respaldo que siempre funciona; la interfaz admite que la Jetson envíe contornos hechos con otro modelo., Ningún modelo ni peso se añade al repositorio ni a las dependencias del proyecto en esta tarea.
- **Tests:** contorno_de_una_zona_es_un_poligono_cerrado_dentro_de_su_caja, la_trayectoria_se_guarda_submuestreada, la_foto_de_un_edificio_que_no_es_maqueta_no_se_guarda, la_frecuencia_sale_de_puntos_no_del_borde
- **Verify:** `uv run pytest -q pulso/tests/test_formas.py app/tests/test_formas.py && test -s docs/spikes/formas.md`
- **Next step:** escribe `contorno_de_una_zona_es_un_poligono_cerrado_dentro_de_su_caja` sobre un cuadro del video sintético

## PU-038 · «Tomar pulso» nueva: antes y después con las formas, veredicto de cámara y la historia del día

- **Type:** feature
- **Priority:** P0
- **Estimate:** 180 min
- **Rubric / Spec:** C2, C3 · la pantalla más importante de la demo
- **Depends on:** PU-034
- **Uses contract:** PU-035, PU-036, PU-037
- **Related:** PU-022, PU-031
- **Paths:** web/src/features/medicion/
- **Reads:** web/src/lib/ui/, web/DESIGN.md, docs/CONTRATO.md
- **Freeze-Allowed:** yes
- **Acceptance:** Recipe: flow · Hero: la torre con sus contornos reales encima de la foto de referencia, y al lado el espectro de antes y el de ahora., Comparación interactiva: un control deslizante entre «antes» y «ahora» sobre la misma foto, con los contornos de cada piso moviéndose según su trayectoria guardada (reproducción a velocidad real y en cámara lenta, con la amplitud exagerada por un factor que se muestra en pantalla: «movimiento ampliado ×N»). Nunca se presenta el movimiento ampliado como el real., Veredicto de cámara en una frase y un diagrama: «La cámara no se movió», «La cámara se movió y se corrigió» o «No se pudo separar el movimiento de la cámara: medición anulada», con las curvas cruda y compensada., Historia del día: una línea de tiempo con todas las pruebas del edificio (aceptadas, rechazadas y eventos sísmicos), la frecuencia con su barra de incertidumbre en cada punto, y dos lecturas grandes: caída desde la primera prueba y caída desde la anterior. Al tocar un punto, la comparación de arriba pasa a ser «primera prueba contra esta»., La pantalla pide `historial` y `formas` con su propio cliente dentro de la carpeta de la pantalla (no edita `web/src/lib/datos/`). Todo número sale de la API. Sin datos, estado vacío que dice qué falta; nunca una gráfica de ejemplo. Una medición sintética lleva su rótulo., Se lee en proyector a 1920×1080: números de frecuencia de 48 px o más, ningún texto por debajo de 16 px. Funciona a 390. Operable con teclado. Respeta movimiento reducido (sin reproducción automática)., `design-lint`, capturas en `.uak-shots/PU-038/` a 1920, 1280 y 390, y `design-critic` SHIP. Las pruebas existentes de la pantalla siguen pasando sin cambiar sus aserciones.
- **Tests:** el_deslizador_cambia_entre_antes_y_ahora, el_veredicto_anulada_no_muestra_frecuencia, la_linea_de_tiempo_muestra_rechazadas_y_eventos, tocar_un_punto_cambia_la_comparacion, el_movimiento_ampliado_lleva_su_factor
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/medicion`
- **Next step:** dibuja la comparación con los dobles de `historial` y `formas` antes de conectar la API

## PU-039 · ¿Hay video público del 19S que sirva para probar el método? Respuesta con fuentes

- **Type:** spike
- **Priority:** P1
- **Estimate:** 60 min
- **Rubric / Spec:** C4 · honestidad ante gobierno
- **Depends on:** PU-005
- **Related:** PU-027
- **Paths:** docs/spikes/video-19s.md
- **Freeze-Allowed:** yes
- **Acceptance:** Busca video público de una cámara fija de la CDMX que muestre los mismos edificios antes y durante o después del sismo del 19 de septiembre de 2017. Por cada candidato: enlace, quién lo publicó, licencia o condiciones de uso, resolución, cuadros por segundo, duración, si la cámara es fija, y qué edificios se ven., Para cada uno responde con criterio técnico si el método se le puede aplicar: se necesita al menos 25 cuadros por segundo reales, movimiento de varios pixeles o subpixel medible sobre el ruido de compresión, referencias fijas a la misma distancia, y un «antes» comparable. Un edificio de 5 pisos vibra a pocos Hz y su movimiento ambiental a cientos de metros es de milésimas de pixel: el documento dice sin rodeos si eso es medible con ese video., Conclusión en tres líneas: sirve, no sirve, o sirve solo como ilustración del movimiento durante el sismo (no como medición de daño)., No se descarga, guarda ni añade al repositorio ningún video. No se nombra ningún edificio real como dañado a partir de un análisis propio. Si no hay nada que sirva, la alternativa honesta se propone por escrito (por ejemplo, un video propio de un edificio real medido dos veces, o los estudios publicados que sí midieron frecuencia antes y después, con su cita).
- **Verify:** `test -s docs/spikes/video-19s.md && grep -q "Conclusión" docs/spikes/video-19s.md`
- **Next step:** busca primero los videos de webcams públicas de la ciudad de ese día y anota cuadros por segundo y resolución
