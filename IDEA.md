# IDEA · Pulso Urbano

> Presentación: domingo 13 de diciembre de 2026, ante la Jefa de Gobierno de la CDMX. Límite interno de construcción: **domingo 13 dic 00:00 (America/Mexico_City)**.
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
Para **Protección Civil de la CDMX**, que después de un sismo fuerte tiene **miles de edificios por revisar y pocos ingenieros**, **Pulso Urbano** le dice **qué edificios revisar primero** midiendo con una cámara cuánto bajó la frecuencia natural de cada edificio respecto a su estado sano, a diferencia de **los acelerómetros instalados edificio por edificio**, que casi ningún edificio tiene.

Ventaja frente a otros equipos: no mostramos una simulación. Medimos una estructura real con una cámara frente al público, la dañamos y se ve el cambio en el mapa. La ciencia existe en papers (monitoreo estructural por video); lo nuevo es convertirla en una herramienta de ciudad.

**Qué es y qué no es** [Decidido]: es **tamizaje para priorizar inspecciones**. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. Esta frase aparece en la pantalla del mapa, en cada informe y en el pitch.

## 2. Usuarios
| Persona | Momento | Necesidad | Paso del flujo |
|---|---|---|---|
| Coordinadora de Protección Civil (centro de mando) | Minutos después de un sismo | Saber a dónde mandar primero a los pocos ingenieros que tiene | 3, 4 |
| Operador del nodo (brigadista o técnico) | Día normal y después del sismo | Tomar el pulso de un edificio sin instalar nada y saber si la medición fue buena | 2, 3, 5 |
| Ingeniero estructural que recibe la lista | Al llegar a un edificio marcado | Ver qué cambió, cuánto y con qué confianza, sin que el sistema finja un diagnóstico | 4, 6 |
| Jefa de Gobierno y su equipo (público del domingo) | 3 a 5 minutos de demo | Entender la idea sin tecnicismos, verla funcionar y saber qué se pide | 1 a 6 |

## 3. Caso de demo
Una **torre a escala** (propuesta del equipo: palitos de paleta, 3 pisos, ≈35 cm, uniones de pegamento blanco que se aflojan con cada sacudida) sobre una mesa. Se le toma el pulso sana, se sacude, se daña y se vuelve a medir: su frecuencia baja y pasa de verde a rojo en el mapa. Por qué este caso: el resultado se conoce de antemano (menos rigidez → menor frecuencia), se repite frente al público y se puede validar contra un acelerómetro.

El software **no depende de la maqueta**: mide cualquier estructura que vibre dentro del cuadro (una regla sujeta a la mesa con una moneda en la punta es el respaldo del equipo) y también un video grabado. Así, si la maqueta no llega, la demo sigue siendo una medición real.

## 4. Flujo de demo (6 pasos, ≤ 5 min; cada paso = una tarea vertical)
| # | El usuario hace | Ve en pantalla | API | Prio |
|---|---|---|---|---|
| 1 | Abre el centro de mando | Mapa de la CDMX con los edificios monitoreados, su color y la lista de prioridad. Un edificio sin línea base está en **gris «sin línea base»**, no en verde | `GET /api/edificios` · `GET /api/stream` | P0 |
| 2 | Apunta la cámara a la torre, le da un golpecito y pulsa «Tomar pulso» | La vibración de cada piso en vivo, el espectro y el resultado: «4.2 Hz ± 0.05». Lo guarda como línea base → el edificio pasa a **verde** | `POST /api/mediciones` · `POST /api/edificios/{id}/linea-base` | P0 |
| 3 | Pulsa «Registrar sismo», sacude y daña la torre, y vuelve a tomar el pulso | **Wow:** la frecuencia cae en la gráfica (antes/después) y el edificio cambia a **rojo** en el mapa sin recargar; la lista de prioridad se reordena y lo pone primero | `POST /api/eventos` · `POST /api/mediciones` | P0 |
| 4 | Abre «Informe para Protección Civil» | Orden de inspección con el porqué de cada edificio en lenguaje llano, cifras con su origen y el aviso de tamizaje. Listo para imprimir | `POST /api/eventos/{id}/informe` | P0 |
| 5 | Mueve el tripié a propósito | Dos curvas: la señal cruda marca la frecuencia de la cámara; la compensada sigue marcando la del edificio | (misma medición, campos `cruda` y `compensada`) | P0 |
| 6 | Muestra la validación | «Cámara 4.21 Hz · acelerómetro 4.18 Hz» en la ficha del edificio, con la diferencia en % | `POST /api/edificios/{id}/referencias` | P1 |

- Wow en una frase: dañamos un edificio a escala frente al público y se ve ponerse en rojo en el mapa de la ciudad, con el informe de inspección listo.
- Segundos hasta el wow: ≤ 90 desde que empieza la parte en vivo (la línea base del paso 2 se puede dejar tomada antes de subir al escenario).
- Plan B: la misma tubería procesa un **video grabado de una medición real** (`--archivo`). No es una animación: es la medición de ayer, y la pantalla lo dice («medición grabada el …»). Además, video de la demo completa grabado por un humano.
- Todo cabe en 1280×720 sin desplazarse, con el aviso de tamizaje dentro del cuadro.

## 5. Núcleo técnico
**El número clave (la frecuencia y su cambio) lo produce un cálculo explicable, nunca el LLM.**

Método [Recomendado], en orden:
1. **Seguimiento.** Se siguen puntos en zonas marcadas: una por piso y al menos dos de referencia que no deben moverse (fondo o mesa de trabajo, **fuera** de la plataforma que tiembla). Flujo óptico Lucas-Kanade piramidal con precisión subpixel; por zona se toma la mediana de sus puntos.
2. **Tiempo real, no nominal.** Las cámaras web no entregan cuadros a ritmo constante. Cada cuadro lleva su marca de tiempo y la señal se remuestrea a una rejilla uniforme antes del análisis. Sin esto la frecuencia sale desplazada.
3. **Compensación de la cámara (capas 2 y 3 de la base de conocimiento).** Con los puntos de referencia se estima por cuadro la traslación y rotación de la cámara y se resta. Después se usa el **movimiento relativo entre pisos** (cada piso respecto al de abajo; el primero respecto a la base), donde el movimiento de la cámara se cancela.
4. **Espectro.** Sin tendencia, ventana de Hann, FFT con relleno de ceros, pico dominante dentro de una banda configurable (por defecto 0.5 a 12 Hz, nunca más de la mitad de los cuadros por segundo reales) e interpolación parabólica del pico.
5. **Calidad e incertidumbre.** Cada medición trae `f0`, `incertidumbre_hz` (resolución de la ventana y dispersión entre sub-ventanas) y `calidad` (prominencia del pico sobre el ruido). Una medición de baja calidad se rechaza con su motivo («se movió la cámara», «poca luz», «ventana corta»); no se guarda como buena.
6. **Semáforo determinista.** `caída = (f_base − f_actual) / f_base`.

| Estado | Regla | Texto en pantalla |
|---|---|---|
| Gris | Sin línea base, o última medición rechazada | «Sin línea base» / «Medición no confiable» |
| Verde | caída < 5 %, o caída menor que la incertidumbre combinada | «Sin cambio medible» |
| Amarillo | 5 % ≤ caída ≤ 15 % | «Revisar pronto» |
| Rojo | caída > 15 % | «Revisar primero» |

Orden de inspección: rojo antes que amarillo; dentro del mismo color, mayor caída primero; en empate, uso prioritario (hospital, escuela, vivienda multifamiliar, otros).

**Conclusiones que salen de la base de conocimiento y cambian el diseño** [Recomendado]:
- **Se mide la vibración libre, no la forzada.** Mientras la mesa sacude, la estructura vibra a la frecuencia de la mesa, no a la suya. El pulso se toma **antes y después**, con la estructura oscilando sola tras un golpecito («tomar el pulso» es literalmente eso). La pantalla de medición lo guía.
- **«Verde» nunca significa «no medido».** La propuesta anterior pintaba de verde un edificio sin línea base; ante gobierno eso es una afirmación falsa. Se añade el estado gris.
- **Un cambio menor que el error de medición no es un cambio.** Con una ventana de 10 s la resolución ronda 0.1 Hz; en una torre de 4 Hz, el umbral amarillo (5 %) son 0.2 Hz. La ventana por defecto es de 10 s o más y el semáforo compara contra la incertidumbre.
- **El deterioro es gradual**, así que el historial importa: la ficha muestra todas las mediciones en el tiempo, no solo dos.
- **Claude no produce cifras.** Escribe la redacción con huecos (`{{caida_pct}}`) que el programa llena con los valores calculados; la salida se valida contra un esquema. Sin llave o sin red, el informe sale de una plantilla fija con las mismas cifras reales, y la pantalla dice cuál de los dos es.
- **Ningún edificio real con nombre aparece marcado como dañado.** Los edificios medidos son las maquetas («Torre A · maqueta»). El mapa puede cargar además un **simulacro de ciudad** (edificios ficticios en zonas reales) para mostrar cómo se ve la priorización a escala; va apagado por defecto y, encendido, cada elemento dice «simulado».
- **La simulación 3D del sismo queda como visión**, no para el domingo: el prototipo visual fue rechazado, su estilo sigue sin decidirse y no pasa por el wow.
- **Privacidad:** del nodo solo salen números (series de desplazamiento, espectro, resultado). No se sube video.

Validación honesta:
- **Sintética (automática, en las pruebas):** un generador crea video de una estructura con frecuencia conocida y una cámara que se mueve más que ella. La prueba exige: señal cruda ≈ 1.3 Hz (la cámara), compensada = 4.2 Hz ± 0.05 (el edificio), y un caso «dañado» de 4.2 → 3.4 Hz que debe dar rojo. Reproduce el resultado que la base de conocimiento reporta como probado en simulación.
- **Física (humana, en la demo):** cámara contra acelerómetro en la azotea de la torre, o un celular con phyphox. El software solo recibe el valor de referencia o un CSV; la lectura del sensor por Arduino es hardware (§9).
- Cómo se reporta: error absoluto en Hz y relativo en % entre cámara y referencia. Lo no medido se muestra como «no medido», nunca como 0.

Arquitectura [Recomendado]:
```
pulso/  motor de medición (Python, NumPy, OpenCV)        app/  FastAPI + SQLite          web/  React (centro de mando)
  cámara o archivo → seguimiento → compensación     →    edificios, mediciones,     →    mapa, lista de prioridad,
  → espectro → f0 ± incertidumbre → POST                  eventos, semáforo, informe,      ficha, medición en vivo,
  (corre en una laptop hoy; en la Jetson después)         SSE para tiempo real             informe, landing
```
- Un solo proceso sirve API y web; la demo corre **en una laptop sin internet**. Supabase (la propuesta original) queda como opción de despliegue posterior: la demo en vivo no debe depender de la red del lugar.
- El motor `pulso/` no importa nada de `app/`, para poder llevarlo tal cual al nodo de campo.

## 6. Datos (contrato en `app/schemas/`)
| Entidad | Campos clave | Fuente (licencia) |
|---|---|---|
| Edificio | `id`, `nombre`, `tipo_uso`, `pisos`, `lat`, `lon`, `es_maqueta`, `simulado`, `linea_base_id` | Capturado por el equipo; los del simulacro son ficticios |
| Medicion | `id`, `edificio_id`, `tomada_en`, `origen` (`camara` · `archivo`), `fps_real`, `duracion_s`, `f0_hz`, `incertidumbre_hz`, `calidad`, `aceptada`, `motivo_rechazo`, `f0_cruda_hz`, `por_piso[]`, `espectro{frecuencias, cruda, compensada}`, `evento_id` | Motor `pulso/` (medición propia) |
| EventoSismico | `id`, `nombre`, `iniciado_en`, `cerrado_en` | Lo registra el operador |
| Estado (derivado) | `edificio_id`, `color`, `caida_pct`, `texto`, `prioridad`, `calculado_con` (ids de las dos mediciones) | Regla de §5 |
| Referencia | `id`, `edificio_id`, `instrumento`, `f0_hz`, `tomada_en` | Acelerómetro o phyphox, capturado por un humano |
| Informe | `evento_id`, `generado_en`, `redaccion` (`claude` · `plantilla`), `orden[]`, `texto`, `aviso_tamizaje` | Cálculo propio + redacción |
| Mapa base | Teselas de OpenStreetMap (ODbL, atribución obligatoria) y un contorno local de respaldo [Por validar] | Spike de mapa |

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
- **Fuera para el domingo (visión):** simulación 3D del sismo con ondas P y S, narración con voz, app móvil para brigadistas, integración con el C5 y con la alerta sísmica, sensor inercial en la cámara.
- **Simulado y rotulado:** el simulacro de ciudad (edificios ficticios). Nada más.
- **Humano, no agentes:** llaves, compras y armado de la maqueta, grabar el video del plan B, ensayos, cualquier cuenta de despliegue.
- Idioma de la interfaz y de los documentos de demo: español. Sin emojis ni texto de relleno en la interfaz.
- Ética y datos: tamizaje, no certificación; sin video de personas fuera del nodo; ningún edificio real señalado como dañado.

## 10. Hechos citables
Verificados en la base de conocimiento (con su fuente allí) el 12 dic 2026:
| Hecho | Fuente |
|---|---|
| 19 sep 2017: M7.1, intraplaca, frontera Puebla-Morelos, a unos 120 km de la ciudad; aceleración máxima de 57 gal en Ciudad Universitaria; la mayoría de los colapsos fueron en edificios de mediana altura | https://unamglobal.unam.mx/global_revista/que-paso-en-el-sismo-2017/ · https://www.redalyc.org/journal/618/61864056001/61864056001.pdf |
| 19 sep 1985: M8.1, costa de Michoacán; 30 gal en Ciudad Universitaria; liberó unas 32 veces más energía que el de 2017 | Mismas fuentes |
| Zonas del suelo: lomas (periodo < 0.5 s), transición (0.5 a 1 s), lago (> 1 s) | https://transparencia.cdmx.gob.mx/storage/app/uploads/public/603/44b/1c6/60344b1c69beb045505965.pdf |
| Regla práctica: periodo del edificio ≈ 0.1 s × número de pisos | Base de conocimiento, `notas/resonancia-edificios.md` |

**Por verificar antes de usarlos en pantalla o en el pitch** (una tarea los confirma con URL o los retira; ningún agente inventa cifras, citas ni enlaces):
- Cuántos edificios colapsaron y cuántos inmuebles se revisaron en la CDMX tras el 19S de 2017, y cuánto tardó la revisión.
- Cuántas cámaras opera el C5.
- Las referencias de medición de vibraciones por video (los trabajos del MIT sobre video como sensor de vibración y los estudios en mesa vibratoria que relacionan caída de frecuencia con daño).
- Que la caída de frecuencia natural es un indicador aceptado de pérdida de rigidez en monitoreo estructural, con una fuente citable.

## 11. Equipo y forma de trabajo
- 3 personas por ahora: 2 en macOS, 1 en Windows (Git Bash, repo fuera de OneDrive). Agentes previstos: Claude Code, Codex y Devin; todos leen `AGENTS.md` y empiezan con `bash .uak/bin/uak next`.
- Los agentes trabajan solos durante la noche: revisión cruzada entre agentes y merge automático tras aprobación (`.uak/PROJECT.md`).
- Si algo cambia la idea (no el código), se anota también en la base de conocimiento.
