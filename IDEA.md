# IDEA · Pulso Urbano

> Presentación: domingo 13 de diciembre de 2026, ante la Jefa de Gobierno de la CDMX. Límite interno de construcción: **sábado 12 dic 12:00, mediodía (America/Mexico_City)**.
> Etiquetas: **[Decidido]** · **[Recomendado]** (lo decidió el planificador con la base de conocimiento; reversible) · **[Por validar]**.
> Todo número del pitch sale de §10 con su fuente. §4 → tareas verticales · §6 → contrato · §7 → spikes · §8 → aceptación.
> Base de conocimiento del equipo (la idea, no el código): https://github.com/devmoraless/base_conocimiento (empieza por `notas/pulso-urbano.md`). Léela antes de proponer cambios de alcance.

## 0. Nombre y marca (fijos desde T0)
- Nombre: **Pulso Urbano** [Decidido] · repo: `JoahanMorales/frecuencIA` · lema: *Le tomamos el pulso a los edificios.*
- Cambiar el nombre después de T−50% requiere una `uak decision` humana.
- Look: la dirección visual se elige mirando capturas en el design lock, nunca con una frase escrita aquí. Insumos para las rondas:
  - Es un **centro de mando** para Protección Civil / C5: pantalla grande y proyector, no celular.
  - Color de marca candidato: morado (`#3E108A`), acento coral (`#F2685A`). El equipo ya dijo «morado, no azul». Verde, amarillo y rojo quedan reservados al semáforo; ningún otro elemento los usa.
  - Lo que el equipo **ya rechazó** (no repetir): ruido de pixeles en vistas lejanas, edificios deformados por exagerar el movimiento, una ciudad inventada que no se parece a la CDMX, animaciones que se leen como bandas y no como ondas.
  - Referencias de producto para capturar: paneles de monitoreo sísmico y de operación urbana (p. ej. el mapa de sismos del USGS, un tablero de operación tipo C5). El agente de diseño busca 2 y las captura; si no hay, sigue sin ellas.

## 1. Una línea
Para **Protección Civil de la CDMX**, que después de un sismo fuerte tiene **miles de edificios por revisar y pocos ingenieros**, **Pulso Urbano** le dice **qué edificios revisar primero** midiendo con una cámara cuánto bajó la frecuencia natural de cada edificio respecto a su estado sano, a diferencia de **los acelerómetros instalados edificio por edificio**, que pocos edificios tienen [Por verificar].

Ventaja frente a otros equipos: no mostramos una simulación. Medimos una estructura real con una cámara frente al público, la dañamos y se ve el cambio en el mapa. La ciencia existe en papers (monitoreo estructural por video; referencias pendientes de confirmar, ver §10). Hasta donde sabemos, no se usa así en la ciudad [Por verificar].

**Qué es y qué no es** [Decidido]: es **tamizaje para priorizar inspecciones**. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. Esta frase aparece en la pantalla del mapa, en cada informe y en el pitch.

**Qué demuestra el prototipo** [Decidido]: el principio, en una estructura a escala excitada a mano. Medir la vibración ambiental de un edificio real con cámaras existentes **no está demostrado aquí**; es lo que el piloto validaría. La frecuencia también cambia con temperatura, humedad y amplitud, y hace falta una línea base previa al sismo.

## 2. Usuarios
| Persona | Momento | Necesidad | Paso del flujo |
|---|---|---|---|
| Coordinadora de Protección Civil (centro de mando) | Minutos después de un sismo | Saber a dónde mandar primero a los pocos ingenieros que tiene | 3, 4 |
| Operador del nodo (brigadista o técnico) | Día normal y después del sismo | Tomar el pulso de un edificio sin instalar nada y saber si la medición fue buena | 2, 3, 5 |
| Ingeniero estructural que recibe la lista | Al llegar a un edificio marcado | Ver qué cambió, cuánto y con qué confianza, sin que el sistema finja un diagnóstico | 4, 6 |
| Jefa de Gobierno y su equipo (público del domingo) | 3 a 5 minutos de demo | Entender la idea sin tecnicismos, verla funcionar y saber qué se pide | 1 a 6 |

## 3. Caso de demo
Una **torre a escala** (propuesta del equipo: palitos de paleta, 3 pisos, ≈35 cm, uniones de pegamento blanco que se aflojan con cada sacudida) sobre una mesa. Se le toma el pulso sana, se sacude, se daña y se vuelve a medir: su frecuencia baja y pasa de verde a rojo en el mapa. Por qué este caso: el resultado se conoce de antemano (menos rigidez → menor frecuencia), se repite frente al público y se puede validar contra un acelerómetro.

El software **no depende de la maqueta**: mide cualquier estructura que vibre dentro del cuadro (una regla sujeta a la mesa es el respaldo del equipo; ponerle una moneda en la punta baja la frecuencia por masa añadida, no por pérdida de rigidez: ilustra el principio y así se dice) y también un video grabado. Así, si la maqueta no llega, la demo sigue siendo una medición real.

## 4. Flujo de demo (7 pasos, ≤ 5 min; cada paso = una tarea vertical)
| # | El usuario hace | Ve en pantalla | API | Prio |
|---|---|---|---|---|
| 0 | Antes de subir al escenario: apunta la cámara y marca las zonas sobre la imagen (una por piso, tres o más de referencia) | Un cuadro de la cámara con los rectángulos dibujados; el nodo dice si la cámara, la luz y los cuadros por segundo alcanzan | `GET /api/nodo/estado` · `GET /api/nodo/cuadro.jpg` · `PUT /api/nodo/zonas` | P0 |
| 1 | Abre el centro de mando | Mapa de la CDMX con los edificios monitoreados, su color y la lista de prioridad. Un edificio sin línea base está en **gris «Sin línea base»**, no en verde | `GET /api/edificios` · `GET /api/stream` | P0 |
| 2 | Pulsa «Tomar pulso» y le da cinco golpecitos a la torre, dejándola oscilar sola entre uno y otro | La vibración de cada piso en vivo, el espectro y el resultado con su incertidumbre. Lo guarda como línea base → el edificio pasa a **verde** | `POST /api/nodo/medir` · `POST /api/edificios/{id}/linea-base` | P0 |
| 3 | Pulsa «Registrar sismo» (todos pasan a gris «Pendiente de medir tras el sismo»), sacude y daña la torre, y vuelve a tomar el pulso | **Wow:** la frecuencia cae en la gráfica (antes/después) y el edificio **cambia de color** en el mapa sin recargar; la lista de prioridad se reordena | `POST /api/eventos` · `POST /api/nodo/medir` | P0 |
| 4 | Abre «Informe para Protección Civil» | Orden de inspección con el porqué de cada edificio en lenguaje llano, cifras con su origen y el aviso de tamizaje. Listo para imprimir | `POST /api/eventos/{id}/informe` | P0 |
| 5 | Una persona mueve suavemente el tripié mientras otra da los golpecitos | Dos curvas: la cruda sin pico claro o con un pico ajeno; la compensada conserva el pico del edificio | (misma medición: `espectro.cruda` y `espectro.compensada`) | P0 |
| 6 | Muestra la validación | Cámara contra acelerómetro en la ficha del edificio, con la diferencia en Hz y en % | `POST /api/edificios/{id}/referencias` | P1 |

- Las cifras que aparecen como ejemplo en este documento (4.2 Hz, 3.4 Hz, ± 0.05) son del caso sintético de las pruebas y ejemplos de formato. La frecuencia de la torre real no se conoce todavía. Ningún fixture servido, captura del landing ni texto del pitch las usa como resultado.
- **El color que salga es el medido y no se fuerza.** El guion dice «cambia de color», no «se pone en rojo». Si la caída da amarillo, es amarillo. Si la torre colapsa o la medición falla, se pasa a la medición grabada, rotulada.
- La línea base se toma el mismo día y con el mismo secado del pegamento que la medición posterior (el pegamento blanco sigue endureciendo un día entero y eso sube la frecuencia).
- Wow en una frase: dañamos un edificio a escala frente al público y se ve cambiar de color en el mapa de la ciudad, con el informe de inspección listo.
- Segundos hasta el wow: ≤ 90 desde que empieza la parte en vivo (el modo sprint admite 90 s; los pasos 0 a 2 se pueden dejar hechos antes).
- Plan B: la misma tubería procesa un **video grabado de una medición real**: `python -m pulso.nodo --archivo <ruta>` con sus zonas en un JSON junto al video. No es una animación: es la medición de ayer, y la pantalla lo dice («medición grabada el …»). Además, video de la demo completa grabado por un humano.
- Todo cabe en 1280×720 sin desplazarse, con el aviso de tamizaje dentro del cuadro.

## 5. Núcleo técnico
**El número clave (la frecuencia y su cambio) lo produce un cálculo explicable, nunca el LLM.**

Método [Recomendado] (referencia académica: pendiente, ver §10), en orden:
1. **Seguimiento.** Se siguen puntos en zonas rectangulares: una por piso y **tres o más de referencia** que no deben moverse, a ambos lados de la torre y a su misma distancia de la cámara (sobre la mesa de trabajo, **fuera** de la plataforma que tiembla; no en la pared del fondo, que tiene otro paralaje). Flujo óptico Lucas-Kanade piramidal con precisión subpixel. Se analiza solo el eje horizontal de la imagen. Desplazamientos en pixeles; no se reportan milímetros.
2. **Tiempo real, no nominal.** En vivo: reloj monótono tomado en un hilo de captura dedicado, al recibir cada cuadro. En archivo: el tiempo de presentación del contenedor; si el nodo grabó el video, guarda un CSV de tiempos junto a él y ese manda. La señal se remuestrea a una rejilla uniforme. Se guardan `fps_real` y `jitter_ms`; se rechaza si `fps_real` < 25 o hay huecos mayores de 100 ms (a 15 cuadros por segundo un modo superior de la torre se pliega dentro de la banda, cerca de una frecuencia «dañada»). La pantalla pide buena luz y exposición fija.
3. **Compensación de la cámara (capas 2 y 3 de la base de conocimiento).** Por cuadro se ajusta una transformación de similitud (traslación y rotación) por mínimos cuadrados robustos sobre **todos** los puntos de referencia, no sobre medianas; primero se aplica a los pisos y después se resta piso contra piso (**movimiento relativo**: cada piso respecto al de abajo, el primero respecto a la base). El residuo del ajuste forma parte de la calidad. El código de referencia de la compensación que el equipo ya probó en simulación sigue en el historial de la base de conocimiento (commit `38f6cf3`) como punto de partida.
4. **Un pulso = varios golpecitos.** Una torre de palitos deja de vibrar en uno a tres segundos (estimación del revisor, no medida), así que una ventana larga sería casi toda ruido. Un pulso son N golpecitos (por defecto 5, en una ventana de 20 s). El motor detecta el inicio de cada golpe por umbral de amplitud, analiza desde 0.1 s después del golpe y siempre el mismo tramo de la caída (del 80 % al 20 % del pico, porque en uniones flojas la frecuencia depende de la amplitud), y estima la frecuencia de cada golpe (sin tendencia, ventana, FFT con relleno de ceros, pico interpolado sobre la magnitud logarítmica, o ajuste de senoide amortiguada).
5. **Qué frecuencia se reporta.** Por golpe, `f` sale de la suma de los espectros de potencia normalizados de las series relativas de todos los pisos. `f0_hz` = mediana entre golpes. La línea base busca en toda la banda (0.5 a 12 Hz, nunca más de la mitad de `fps_real`); las mediciones siguientes buscan entre 0.5·f_base y 1.15·f_base para no saltar a otro modo; si el pico dominante global queda fuera de ese rango, la calidad lo marca.
6. **Calidad e incertidumbre.** `incertidumbre_hz` = desviación estándar entre golpes (1 sigma), con piso de 0.02 Hz. `calidad` va de 0 a 1 (prominencia del pico, puntos que sobrevivieron, residuo de las referencias); el umbral de aceptación está en un solo archivo de configuración. Se rechaza, con motivo en español, por: menos de 3 golpes válidos, menos de 4 ciclos útiles por golpe, más de 30 % de puntos perdidos, residuo de referencias alto, `fps_real` < 25, pico poco prominente. **Que la cámara se mueva no es motivo de rechazo** (el paso 5 de la demo la mueve a propósito). Una medición rechazada no se guarda como buena.
7. **Semáforo determinista.** `caida_pct = 100 · (f_base − f_actual) / f_base` (0 a 100, un decimal) y `u_pct = 100 · √(inc_base² + inc_actual²) / f_base`. Reglas, evaluadas **en este orden**:

| # | Regla | Color | Texto en pantalla |
|---|---|---|---|
| 1 | Sin línea base | Gris | «Sin línea base» |
| 2 | Hay un evento abierto y ninguna medición aceptada posterior a su inicio | Gris | «Pendiente de medir tras el sismo» |
| 3 | `u_pct` > 5 | Gris | «Medición no concluyente» |
| 4 | `caida_pct − u_pct` > 15 | Rojo | «Revisar primero» |
| 5 | `caida_pct` ≥ 5 y `caida_pct` > `u_pct` | Amarillo | «Revisar pronto» |
| 6 | En otro caso | Verde | «Sin cambio medible» |

El estado se calcula solo con la última medición **aceptada**; una rechazada muestra un aviso y no cambia el color. Si `caida_pct` < −5 queda en verde con la nota «la frecuencia subió; revisar la línea base». Los umbrales de 5 % y 15 % son **umbrales de demostración, sin calibrar**; así se rotulan en la ficha y en el informe.

Orden de inspección: rojo antes que amarillo; dentro del mismo color, mayor caída primero; en empate, `tipo_uso` (hospital, escuela, vivienda, otro).

**Conclusiones que salen de la base de conocimiento y cambian el diseño** [Recomendado]:
- **Se mide la vibración libre, no la forzada.** Mientras la mesa sacude, la estructura vibra a la frecuencia de la mesa, no a la suya. El pulso se toma **antes y después**, con la estructura oscilando sola tras cada golpecito («tomar el pulso» es literalmente eso). La pantalla de medición lo guía.
- **«Verde» nunca significa «no medido».** La propuesta anterior pintaba de verde un edificio sin línea base; ante gobierno eso es una afirmación falsa. Se añade el estado gris, que también cubre al edificio que aún no se vuelve a medir después del sismo: no conserva el verde de antes.
- **Un cambio menor que el error de medición no es un cambio, y una medición imprecisa no es un verde.** En vibración libre la precisión la limita el amortiguamiento, no el largo de la ventana; por eso se mide con varios golpes, la incertidumbre es la dispersión entre ellos y el semáforo la usa (reglas 3 a 5).
- **El deterioro es gradual**, así que el historial importa: la ficha muestra todas las mediciones en el tiempo, no solo dos.
- **Claude no produce cifras.** Escribe la redacción con huecos (`{{caida_pct}}`) que el programa llena con los valores calculados; la salida se valida contra un esquema. Sin llave o sin red, el informe sale de una plantilla fija con las mismas cifras reales, y la pantalla dice cuál de los dos es.
- **Ningún edificio real con nombre aparece marcado como dañado.** Los edificios medidos son las maquetas («Torre A · maqueta»), ubicadas en un espacio abierto (una plaza), nunca sobre la huella de un edificio. El mapa puede cargar además un **simulacro de ciudad** (edificios ficticios con nombres genéricos, «Edificio simulado 07», en puntos que no coinciden con hospitales, escuelas ni inmuebles identificables) para mostrar cómo se ve la priorización a escala; va apagado por defecto y, encendido, cada elemento dice «simulado» y lleva `demo_data: true`.
- **La simulación 3D del sismo queda como visión**, no para el domingo: el prototipo visual fue rechazado, su estilo sigue sin decidirse y no pasa por el wow.
- **Privacidad:** del nodo solo salen números (series de desplazamiento, espectro, resultado). No se guarda ni se sube video; el cuadro para marcar zonas solo se entrega a la misma máquina.

Validación honesta:
- **Sintética (automática, en las pruebas):** un generador crea video de una estructura con frecuencia conocida que se parece a la demo real, no senoides estables: oscilación libre amortiguada (amortiguamiento de 2 a 8 %) con varios golpes, amplitud de 0.2 a 2 pixeles, tiempos de cuadro irregulares y cuadros perdidos, ruido y cambio de brillo, textura que el seguimiento pueda seguir, y cámara que se mueve más que la estructura (un caso senoidal a 1.3 Hz y otro aleatorio de baja frecuencia). Las pruebas exigen: señal cruda dominada por la cámara, compensada = 4.2 Hz ± 0.05; caso «amarillo» 4.2 → 3.9 Hz; caso «rojo» 4.2 → 3.4 Hz. Reproduce el resultado que la base de conocimiento reporta como probado en simulación. Una medición sintética lleva `origen: sintetico` y `demo_data: true` y no se puede guardar como real.
- **Física (humana, en la demo):** cámara contra acelerómetro en la azotea de la torre, o un celular con phyphox. El software solo recibe el valor de referencia o un CSV; la lectura del sensor por Arduino es hardware (§9).
- Cómo se reporta: error absoluto en Hz y relativo en % entre cámara y referencia. Lo no medido se muestra como «no medido», nunca como 0.

Arquitectura [Recomendado]:
```
pulso/  motor de medición (Python, NumPy, OpenCV)        app/  FastAPI + SQLite          web/  React (centro de mando)
  cámara o archivo → seguimiento → compensación     →    edificios, mediciones,     →    mapa, lista de prioridad,
  → espectro → f0 ± incertidumbre → POST                  eventos, semáforo, informe,      ficha, medición en vivo,
  (corre en una laptop hoy; en la Jetson después)         SSE para tiempo real             informe, landing
```
- Un solo proceso sirve API y web; la demo corre **en una laptop sin internet**. `app/` puede importar `pulso/` (nunca al revés) y lo corre en un hilo del mismo proceso: es el **nodo local** (`/api/nodo/…`), lo que permite tomar el pulso desde el navegador. El mismo motor corre aparte por línea de comandos (`python -m pulso.nodo`) y publica en `POST /api/mediciones`: así operará un nodo de campo. Supabase (la propuesta original) queda como opción de despliegue posterior: la demo en vivo no debe depender de la red del lugar.
- El motor `pulso/` no importa nada de `app/`, para poder llevarlo tal cual al nodo de campo.

## 6. Datos (contrato en `app/schemas/`)
Convenciones: unidades en el nombre del campo (`_hz`, `_s`, `_pct`, `_px`, `_ms`); tiempos ISO 8601 en UTC; `_pct` va de 0 a 100 con un decimal; lo no medido es `null`, nunca 0.
| Entidad | Campos clave | Fuente (licencia) |
|---|---|---|
| Edificio | `id`, `nombre`, `tipo_uso` (`hospital` · `escuela` · `vivienda` · `otro`), `pisos`, `lat`, `lon`, `es_maqueta`, `demo_data` (verdadero en los del simulacro), `linea_base_id`, `estado` (embebido al leer) | Capturado por el equipo; los del simulacro son ficticios |
| Medicion | `id`, `edificio_id`, `tomada_en`, `origen` (`camara` · `archivo` · `sintetico`), `demo_data`, `fps_real`, `jitter_ms`, `duracion_s`, `golpes_validos`, `f0_hz`, `incertidumbre_hz` (1 sigma), `calidad` (0 a 1), `aceptada`, `motivo_rechazo`, `f0_cruda_hz`, `por_piso[]` = `{piso, f_hz, amplitud_px}`, `espectro` = `{frecuencias_hz[], cruda[], compensada[]}`, `evento_id` (lo asigna el servidor: el evento abierto) | Motor `pulso/` (medición propia) |
| Zonas | `pisos[]` = `{n, x, y, ancho, alto}`, `referencias[]` = `{x, y, ancho, alto}`, en pixeles del cuadro | Las marca el operador |
| EventoSismico | `id`, `nombre`, `iniciado_en`, `cerrado_en` | Lo registra el operador |
| Estado (derivado) | `edificio_id`, `color` (`gris` · `verde` · `amarillo` · `rojo`), `caida_pct`, `u_pct`, `texto`, `nota`, `prioridad`, `calculado_con` (ids de las dos mediciones) | Regla de §5 |
| Referencia | `id`, `edificio_id`, `instrumento`, `f0_hz`, `tomada_en`, `medicion_id` (contra cuál medición por cámara se compara) | Acelerómetro o phyphox, capturado por un humano |
| Informe | `evento_id`, `generado_en`, `redaccion` (`claude` · `plantilla`), `demo_data`, `orden[]`, `texto`, `aviso_tamizaje` | Cálculo propio + redacción |
| Mapa base | Teselas de OpenStreetMap (ODbL, atribución obligatoria) y un contorno local de respaldo [Por validar] | Spike de mapa |

Rutas (el detalle y un ejemplo JSON de cada una van en `docs/CONTRATO.md`): `GET/POST /api/edificios` · `GET /api/edificios/{id}` · `POST /api/edificios/{id}/linea-base` con `{medicion_id}` · `POST /api/mediciones` · `GET/POST /api/eventos` · `GET /api/eventos/abierto` · `POST /api/eventos/{id}/cerrar` · `GET /api/eventos/{id}/prioridad` · `GET/POST /api/eventos/{id}/informe` · `GET/POST /api/edificios/{id}/referencias` · `GET /api/nodo/estado` · `GET /api/nodo/cuadro.jpg` · `PUT /api/nodo/zonas` · `POST /api/nodo/medir` con `{edificio_id, duracion_s, como_linea_base}` · `GET /api/stream` (SSE con los eventos `medicion`, `estado`, `evento` y `nodo_progreso` = `{t_s, por_piso_px[], cruda_px, golpes_detectados, restante_s}`).

## 7. IA y APIs externas (cada una = un spike de 30 min + un respaldo)
| Uso | Modelo/API [Por validar] | Dueño de la llave | Respaldo |
|---|---|---|---|
| Redacción del informe con huecos | Claude por la API de Anthropic; el id del modelo va fijo en un solo archivo de configuración y el spike confirma que existe | Joahan (la pone en `.env`; ningún agente la pide ni la lee) | Plantilla fija con las mismas cifras; la pantalla dice «redacción por plantilla» |
| Mapa base | Teselas de OpenStreetMap | Sin llave | Contorno local de la CDMX servido por la app (sin internet) |
| Cámara | OpenCV `VideoCapture` en macOS y Windows | Sin llave | Archivo de video (`--archivo`) |

## 8. Criterios → evidencia
No hay rúbrica oficial publicada que el equipo haya compartido [Por validar: confirmar formato, minutos y si hay pantalla]. Criterios de trabajo propuestos por el planificador:
| Criterio (de trabajo, no oficial) | Peso | Paso o artefacto que lo prueba |
|---|---|---|
| C1 · La demo funciona en vivo, de la cámara al mapa | 35 | Pasos 2 y 3; prueba de punta a punta con video sintético |
| C2 · Es claro y útil para Protección Civil | 25 | Pasos 1 y 4; mapa, lista de prioridad e informe en lenguaje llano |
| C3 · Credibilidad técnica y honestidad | 25 | Pasos 5 y 6; incertidumbre, estado gris, aviso de tamizaje, límites |
| C4 · Es viable como piloto para la ciudad | 15 | Landing, guion y propuesta al gobierno (piloto en edificios públicos) |

## 9. Alcance
- **Fuera hasta que el equipo lo pida explícitamente:** código específico de la Jetson (cámara CSI, despliegue en la placa), firmware de Arduino, control del servo y de la mesa, lectura del MPU6050, sincronización mesa-web. El motor se escribe portable para que ese paso sea solo cambiar la fuente de video.
- **Sin despliegue en la nube para el domingo:** la demo corre en una laptop y es reproducible desde un clon limpio en 5 minutos o menos. Los archivos de despliegue quedan escritos, pero nadie crea cuentas.
- **Fuera para el domingo (visión):** simulación 3D del sismo con ondas P y S, narración con voz, app móvil para brigadistas, integración con el C5 y con la alerta sísmica, sensor inercial en la cámara.
- **Simulado y rotulado:** el simulacro de ciudad (edificios ficticios). Nada más.
- **Humano, no agentes:** llaves, compras y armado de la maqueta, grabar el video del plan B, ensayos, cualquier cuenta de despliegue.
- Idioma de la interfaz y de los documentos de demo: español. Sin emojis ni texto de relleno en la interfaz.
- Ética y datos: tamizaje, no certificación; sin video de personas fuera del nodo; ningún edificio real señalado como dañado.

## 10. Hechos citables
Tomados de la base de conocimiento el 12 dic 2026. La base los atribuye a un documento interno y a una lista de fuentes; **qué URL respalda cada cifra está por confirmar abriendo la fuente** (tarea PU-005). Hasta entonces no van en pantalla ni en el pitch.
| Hecho | Fuente |
|---|---|
| 19 sep 2017: M7.1, intraplaca, frontera Puebla-Morelos, a unos 120 km de la ciudad; aceleración máxima de 57 gal en Ciudad Universitaria; la mayoría de los colapsos fueron en edificios de mediana altura | https://unamglobal.unam.mx/global_revista/que-paso-en-el-sismo-2017/ · https://www.redalyc.org/journal/618/61864056001/61864056001.pdf |
| 19 sep 1985: M8.1, costa de Michoacán; 30 gal en Ciudad Universitaria; liberó unas 32 veces más energía que el de 2017 | Mismas fuentes |
| Zonas del suelo: lomas (periodo < 0.5 s), transición (0.5 a 1 s), lago (> 1 s) | https://transparencia.cdmx.gob.mx/storage/app/uploads/public/603/44b/1c6/60344b1c69beb045505965.pdf |
| Regla empírica: periodo del edificio ≈ 0.1 s × número de pisos | Base de conocimiento, `notas/resonancia-edificios.md`; sin fuente externa en la base |

**Por verificar antes de usarlos en pantalla o en el pitch** (una tarea los confirma con URL o los retira; ningún agente inventa cifras, citas ni enlaces):
- Cuántos edificios colapsaron y cuántos inmuebles se revisaron en la CDMX tras el 19S de 2017, y cuánto tardó la revisión.
- Cuántas cámaras opera el C5.
- Que pocos edificios de la ciudad tienen instrumentación sísmica, y que este método no se usa hoy en la ciudad.
- Las referencias de medición de vibraciones por video (los trabajos del MIT sobre video como sensor de vibración y los estudios en mesa vibratoria que relacionan caída de frecuencia con daño).
- Que la caída de frecuencia natural es un indicador aceptado de pérdida de rigidez en monitoreo estructural, con una fuente citable.

## 11. Equipo y forma de trabajo
- 3 personas por ahora: 2 en macOS, 1 en Windows (Git Bash, repo fuera de OneDrive). Agentes previstos: Claude Code, Codex y Devin; todos leen `AGENTS.md` y empiezan con `bash .uak/bin/uak next`.
- Los agentes trabajan solos durante la noche: revisión cruzada entre agentes y merge automático tras aprobación (`.uak/PROJECT.md`).
- Si algo cambia la idea (no el código), se anota también en la base de conocimiento.
