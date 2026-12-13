# Contrato de datos · Pulso Urbano

Fuente de verdad: `IDEA.md` §6. Los esquemas pydantic viven en `app/schemas/` y este documento describe cada ruta y cada evento de tiempo real con un ejemplo JSON. Los ejemplos marcados con `<!-- esquema: … -->` se validan contra su esquema en `app/tests/test_contrato.py`: si el documento y los esquemas se separan, la prueba falla.

Las cifras de los ejemplos (4.2 Hz, 3.4 Hz, ± 0.05 Hz) son las del caso sintético de las pruebas, con `origen: sintetico` y `demo_data: true`. No son mediciones de la torre real y no se muestran como resultado en ninguna pantalla.

Antes de empujar un cambio a este contrato: `uak msg impact:PU-002 --kind contract "qué cambió · qué hacer"`.

## 1. Convenciones

- **Unidades en el nombre del campo:** `_hz` (hertz), `_s` (segundos), `_ms` (milisegundos), `_px` (pixeles de la imagen), `_pct` (porcentaje).
- **Tiempos:** ISO 8601 en UTC con sufijo `Z` (`2026-12-12T08:00:00Z`). El servidor acepta cualquier zona explícita y la convierte a UTC; un tiempo sin zona responde 422.
- **`_pct`:** de 0 a 100, con un decimal. Excepciones: `caida_pct` es negativa si la frecuencia subió, y `u_pct` no tiene tope superior.
- **Lo no medido es `null`, nunca 0.** La interfaz lo muestra como «no medido».
- **`incertidumbre_hz`:** desviación estándar entre golpes, 1 sigma. El motor aplica un piso de 0.02 Hz.
- **`calidad`:** de 0 a 1.
- **Identificadores:** cadenas opacas de 1 a 64 caracteres que asigna el servidor. Los clientes no deducen nada de su forma.
- **`demo_data: true`:** dato sintético o del simulacro. La interfaz lo rotula siempre.
- **Campos de más** en un cuerpo se ignoran. Todos los campos de un esquema aparecen en la respuesta, con `null` cuando no hay valor.
- **Solo números:** ninguna ruta recibe ni guarda video. El único recurso con imagen es `GET /api/nodo/cuadro.jpg`, que solo se entrega a la misma máquina.

### Enumeraciones

| Campo | Valores |
|---|---|
| `Edificio.tipo_uso` | `hospital` · `escuela` · `vivienda` · `otro` |
| `Medicion.origen` | `camara` · `archivo` · `sintetico` |
| `Estado.color` | `gris` · `verde` · `amarillo` · `rojo` |
| `Informe.redaccion` | `claude` · `plantilla` |
| `NodoEstado.fuente` | `camara` · `archivo` |

### Errores

Todo error responde JSON con `detail`. En 404 y 409, `detail` es un mensaje en español listo para mostrarse:

```json
{"detail": "No existe el edificio edi-desconocido."}
```

En 422 (cuerpo que no cumple el esquema), `detail` es la lista de errores de validación de FastAPI (`loc`, `msg`, `type` por cada error).

## 2. Entidades

Un ejemplo válido de cada una está en `app/fixtures/` (solo para pruebas).

### Edificio

| Campo | Tipo | Notas |
|---|---|---|
| `id` | cadena | Lo asigna el servidor |
| `nombre` | cadena | Las maquetas se llaman «Torre A · maqueta»; ningún edificio real con nombre |
| `tipo_uso` | enumeración | `hospital` · `escuela` · `vivienda` · `otro` |
| `pisos` | entero ≥ 1 | |
| `lat`, `lon` | número | Grados decimales, WGS 84 |
| `es_maqueta` | booleano | |
| `demo_data` | booleano | Verdadero en los edificios del simulacro |
| `linea_base_id` | cadena o `null` | `id` de la Medicion que es su línea base |
| `estado` | Estado | Embebido al leer; no se guarda |

`GET /api/edificios/{id}` añade `mediciones[]`: el historial completo, de la más antigua a la más reciente, aceptadas y rechazadas.

### Medicion

| Campo | Tipo | Notas |
|---|---|---|
| `id` | cadena | Lo asigna el servidor |
| `edificio_id` | cadena | |
| `tomada_en` | tiempo UTC | Con `origen: archivo`, la fecha de grabación si el archivo la trae |
| `origen` | enumeración | `camara` · `archivo` · `sintetico` |
| `demo_data` | booleano | Obligatoriamente `true` si `origen` es `sintetico` |
| `fps_real` | número > 0 | Cuadros por segundo medidos, no nominales |
| `jitter_ms` | número ≥ 0 | Irregularidad entre cuadros |
| `duracion_s` | número > 0 | Largo de la ventana de medición |
| `golpes_validos` | entero ≥ 0 | |
| `f0_hz` | número > 0 o `null` | Mediana entre golpes. Obligatoria si `aceptada` |
| `incertidumbre_hz` | número ≥ 0 o `null` | 1 sigma entre golpes. Obligatoria si `aceptada` |
| `calidad` | número de 0 a 1 o `null` | Obligatoria si `aceptada` |
| `aceptada` | booleano | Una rechazada se guarda como rechazada y no cambia el color |
| `motivo_rechazo` | cadena o `null` | En español. Obligatorio si `aceptada` es `false`; `null` si es `true` |
| `f0_cruda_hz` | número > 0 o `null` | Pico de la señal sin compensar la cámara |
| `por_piso[]` | lista | `{piso, f_hz, amplitud_px}`; `piso` ≥ 1, los otros dos pueden ser `null` |
| `espectro` | objeto o `null` | `{frecuencias_hz[], cruda[], compensada[]}`, las tres listas del mismo largo |
| `camara` | objeto o `null` | Veredicto de la cámara (ver **Camara**). `null` si la medición es anterior a este bloque o se rechazó antes de compensar |
| `evento_id` | cadena o `null` | **Lo asigna el servidor:** el evento abierto al recibirla. Si el cliente lo envía, se ignora |

### Camara

El bloque `camara` de una Medicion: cuánto se movió la cámara durante la medición y qué decidió el motor (`pulso/veredicto.py`). Lo calcula cualquier nodo que mida (la laptop hoy, la Jetson después) y viaja dentro de `POST /api/mediciones`. Es opcional al leer: una medición guardada antes de este bloque no lo trae, sigue siendo válida y se sirve con `camara: null`. También es `null` cuando la medición se rechazó antes de poder compensar (pocos cuadros, menos de 25 cuadros por segundo, huecos, puntos perdidos o menos de tres referencias útiles): no medido, no «quieta».

| Campo | Tipo | Notas |
|---|---|---|
| `movimiento_px` | número ≥ 0 | RMS del movimiento horizontal de las zonas de referencia durante toda la ventana |
| `rotacion_grados` | número ≥ 0 | Pico del giro de la cámara respecto al primer cuadro |
| `residuo_px` | número ≥ 0 | Lo que queda en las referencias tras compensar (mediana por cuadro del residuo del ajuste) |
| `f_camara_hz` | número > 0 o `null` | Pico del movimiento de la cámara dentro de la banda de 0.5 a 12 Hz; `null` si la cámara está quieta o no hay un pico |
| `decision` | enumeración | `quieta` · `compensada` · `anulada` |
| `explicacion` | cadena | Una o dos frases en español para el operador, con las cifras medidas |

Qué hace el motor con cada decisión:

| `decision` | Cuándo | Qué se hace | `aceptada` |
|---|---|---|---|
| `quieta` | `movimiento_px` < 0.02 y `rotacion_grados` < 0.03: las referencias se movieron menos que el ruido del seguimiento | Nada: la frecuencia sale de los pisos tal cual, sin restar el ajuste de las referencias | La decide el resto de la medición |
| `compensada` | La cámara se movió, `residuo_px` ≤ 0.5 y su movimiento no cae sobre la torre | Se resta el movimiento de la cámara a cada piso y después piso contra piso | La decide el resto de la medición |
| `anulada` | `residuo_px` > 0.5, **o** la cámara se mueve con amplitud comparable dentro de la banda de la torre | La medición se rechaza: `aceptada: false`, `f0_hz`, `incertidumbre_hz` y cada `por_piso[].f_hz` van en `null`, y `motivo_rechazo` lo dice | Siempre `false` |

«Dentro de la banda de la torre» es la frecuencia de la torre más o menos la resolución del tramo analizado (frecuencia ÷ ciclos útiles por golpe; con la torre sintética, ± 0.6 Hz), y nunca menos de ± 0.3 Hz. «Amplitud comparable» compara, en el último piso y dentro de esa banda, el movimiento que metió la cámara (señal cruda menos compensada) con el de la torre que queda tras compensar (RMS de toda la ventana): se anula si la razón es 0.3 o más. Como la torre solo suena un rato después de cada golpe y la cámara vibra todo el tiempo, una razón de 0.3 corresponde a una cámara de unos 0.12 px contra golpes de 1.5 px: lo que mide la torre al final del tramo que se analiza (10 % del pico). En `anulada` el servidor responde 422 a una medición que llegue aceptada o con `f0_hz`. `espectro` y `f0_cruda_hz` sí se entregan, para poder dibujar por qué se anuló.

Los umbrales viven en `pulso/config.py` (`CAMARA_QUIETA_PX`, `CAMARA_QUIETA_GRADOS`, `RESIDUO_MAXIMO_PX`, `SEPARACION_MINIMA_CAMARA_HZ`, `RAZON_CAMARA_COMPARABLE`). Son **umbrales de demostración**: salen de las mediciones de abajo, hechas con el video sintético (`origen: sintetico`), y no están calibrados con video real.

| Caso sintético (torre a 4.2 Hz, golpes de 1.5 px) | `movimiento_px` | `rotacion_grados` | `residuo_px` | Razón cámara/torre en la banda | `decision` | Frecuencia entregada |
|---|---|---|---|---|---|---|
| Cámara fija, 31 videos (10 con el doble de ruido de sensor) | 0.0012 a 0.0053 | 0.0020 a 0.0089 | 0.019 a 0.048 | 0.001 | `quieta` | 4.199 a 4.202 Hz |
| Cámara senoidal a 1.3 Hz, 4 px y 0.3 grados, 3 videos | 2.74 a 2.76 | 0.42 | 0.026 a 0.045 | 0.003 | `compensada` | 4.200 a 4.204 Hz |
| Cámara aleatoria lenta (0.1 a 1.5 Hz), 3 videos | 1.01 a 1.30 | 0.30 | 0.029 a 0.039 | 0.003 | `compensada` | 4.199 a 4.203 Hz |
| Cámara de 1.5 px a 2.2, 2.7 y 3.2 Hz (a 1 Hz o más por debajo) | 0.99 | 0.42 | 0.029 | 0.002 a 0.003 | `compensada` | 4.194 a 4.201 Hz |
| Cámara de 1.5 px a 5.2, 5.7 y 6.2 Hz (a 1 Hz o más por encima) | 0.99 | 0.42 | 0.029 | 0.015 a 0.028 | `compensada` | 4.200 a 4.202 Hz |
| Cámara de 1.5 px a 3.6, 3.95, 4.2, 4.45 y 4.8 Hz (a 0.6 Hz o menos) | 0.99 | 0.42 | 0.029 | 2.1 a 4.8 | `anulada` | ninguna |
| Cámara a 4.0 Hz sin giro, de 0.1 px | 0.069 | 0.002 | 0.022 | 0.25 | `compensada` | 4.202 Hz |
| Cámara a 4.0 Hz sin giro, de 0.25, 0.5, 1 y 4 px | 0.17 a 2.83 | 0.002 a 0.003 | 0.024 a 0.027 | 0.63 a 10.2 | `anulada` | ninguna |
| Solo la cámara, torre sin golpear, a 1.3 Hz y a 4.0 Hz | 2.75 | 0.42 | 0.034 | a 1.3 Hz la cámara no llega al ruido en esa banda; 1958 a 4.0 Hz | `compensada` (1.3 Hz) y `anulada` (4.0 Hz) | ninguna: rechazadas las dos |

Lo que estas mediciones **no** demuestran: en el video sintético la compensación es casi perfecta (con la torre quieta queda alrededor de 0.2 % o menos del movimiento de la cámara), así que aun con la cámara encima de la torre la frecuencia calculada salió entre 4.189 y 4.202 Hz (error de 0.011 Hz o menos). La regla de `anulada` no nace de un error medido en la simulación: es una regla conservadora, porque con video real (paralaje, obturador rodante, referencias que también tiemblan) nadie ha medido cuánto movimiento de la cámara se cuela, y si se cuela justo en la frecuencia de la torre no hay forma de distinguirlo. Tampoco se probaron movimientos de cámara menores de 0.03 px: el generador de video no los produce con precisión.

Ejemplo con la cámara quieta (el espectro va recortado a seis puntos):

<!-- esquema: Medicion -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:20:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 29.45,
  "jitter_ms": 6.49,
  "duracion_s": 19.96,
  "golpes_validos": 5,
  "f0_hz": 4.199,
  "incertidumbre_hz": 0.02,
  "calidad": 0.979,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 4.286,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 4.201,
      "amplitud_px": 0.669
    },
    {
      "piso": 2,
      "f_hz": 4.198,
      "amplitud_px": 0.484
    },
    {
      "piso": 3,
      "f_hz": 4.2,
      "amplitud_px": 0.191
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5205,
      1.2383,
      3.4846,
      3.9796,
      4.248,
      11.9771
    ],
    "cruda": [
      0.0065,
      0.0004,
      0.0507,
      0.6399,
      0.8798,
      0.0003
    ],
    "compensada": [
      0.0065,
      0.0004,
      0.0506,
      0.6387,
      0.8801,
      0.0003
    ]
  },
  "camara": {
    "movimiento_px": 0.0034,
    "rotacion_grados": 0.002,
    "residuo_px": 0.0207,
    "f_camara_hz": null,
    "decision": "quieta",
    "explicacion": "La cámara no se movió: las referencias se movieron 0.003 px, por debajo del ruido del seguimiento (0.02 px). No se corrigió nada."
  },
  "id": "med-camara-quieta",
  "evento_id": null
}
```

Ejemplo anulado (cámara a 4.0 Hz y torre a 4.2 Hz, las dos de 1.5 px):

<!-- esquema: Medicion -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:25:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 29.55,
  "jitter_ms": 5.88,
  "duracion_s": 19.97,
  "golpes_validos": 5,
  "f0_hz": null,
  "incertidumbre_hz": null,
  "calidad": 0.0,
  "aceptada": false,
  "motivo_rechazo": "la cámara vibró a 4.0 Hz, casi a la misma frecuencia que la torre y con una amplitud comparable: no se puede saber cuál de las dos se midió. Fije la cámara (trípode o apoyo firme, sin tocar la mesa) y repita la medición",
  "f0_cruda_hz": 4.0,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": null,
      "amplitud_px": 0.644
    },
    {
      "piso": 2,
      "f_hz": null,
      "amplitud_px": 0.48
    },
    {
      "piso": 3,
      "f_hz": null,
      "amplitud_px": 0.176
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5222,
      1.2405,
      3.4871,
      3.98,
      4.2493,
      11.9766
    ],
    "cruda": [
      0.0001,
      0.0,
      0.0008,
      1.0,
      0.0152,
      0.0
    ],
    "compensada": [
      0.0067,
      0.0004,
      0.0443,
      0.6811,
      0.8792,
      0.0006
    ]
  },
  "camara": {
    "movimiento_px": 0.9885,
    "rotacion_grados": 0.417,
    "residuo_px": 0.0288,
    "f_camara_hz": 4.0,
    "decision": "anulada",
    "explicacion": "No se pudo separar el movimiento de la cámara del de la torre: la cámara vibró a 4.0 Hz, dentro de la banda de la torre, con 4.7 veces su amplitud. Medición anulada."
  },
  "id": "med-camara-anulada",
  "evento_id": null
}
```

El ejemplo de `compensada` es el de `POST /api/mediciones`.

### Zonas

En pixeles del cuadro que entrega `GET /api/nodo/cuadro.jpg`; `(x, y)` es la esquina superior izquierda. Enteros.

| Campo | Tipo | Notas |
|---|---|---|
| `pisos[]` | lista, al menos 1 | `{n, x, y, ancho, alto}`; `n` es el número de piso (1 = el más bajo), sin repetir |
| `referencias[]` | lista, al menos 3 | `{x, y, ancho, alto}`; zonas que no deben moverse |

### EventoSismico

| Campo | Tipo | Notas |
|---|---|---|
| `id` | cadena | Lo asigna el servidor |
| `nombre` | cadena | |
| `iniciado_en` | tiempo UTC | |
| `cerrado_en` | tiempo UTC o `null` | `null` mientras está abierto. Solo hay un evento abierto a la vez |

### Estado (derivado)

Se calcula con la regla de `IDEA.md` §5 paso 7; nunca se guarda ni lo produce un modelo de lenguaje.

| Campo | Tipo | Notas |
|---|---|---|
| `edificio_id` | cadena | |
| `color` | enumeración | `gris` · `verde` · `amarillo` · `rojo` |
| `caida_pct` | número o `null` | `100 · (f_base − f_actual) / f_base`, un decimal. `null` sin línea base o sin medición posterior; nunca 0 por omisión. Negativa si la frecuencia subió |
| `u_pct` | número ≥ 0 o `null` | `100 · √(inc_base² + inc_actual²) / f_base`, un decimal. `null` en los mismos casos |
| `texto` | cadena fija | Una de las seis de la tabla siguiente |
| `nota` | cadena o `null` | Por ejemplo «la frecuencia subió; revisar la línea base» |
| `prioridad` | entero ≥ 1 o `null` | Lugar en el orden de inspección (1 = primero). `null` en gris y verde |
| `calculado_con` | objeto | `{linea_base_id, medicion_id}`: las dos mediciones usadas; cada una `null` si no existe |

| Regla (en este orden) | `color` | `texto` | `caida_pct` y `u_pct` |
|---|---|---|---|
| Sin línea base | `gris` | «Sin línea base» | `null` |
| Evento abierto sin medición aceptada posterior a su inicio | `gris` | «Pendiente de medir tras el sismo» | `null` |
| `u_pct` > 5 | `gris` | «Medición no concluyente» | con valor |
| `caida_pct − u_pct` > 15 | `rojo` | «Revisar primero» | con valor |
| `caida_pct` ≥ 5 y `caida_pct` > `u_pct` | `amarillo` | «Revisar pronto» | con valor |
| En otro caso | `verde` | «Sin cambio medible» | con valor |

Los umbrales de 5 % y 15 % son umbrales de demostración, sin calibrar. Recién fijada la línea base y sin otra medición, las dos entradas de `calculado_con` son la misma Medicion y `caida_pct` es `0.0` (calculada, no supuesta).

### Referencia

| Campo | Tipo | Notas |
|---|---|---|
| `id` | cadena | Lo asigna el servidor |
| `edificio_id` | cadena | |
| `instrumento` | cadena | Por ejemplo «acelerómetro» o «phyphox» |
| `f0_hz` | número > 0 | |
| `tomada_en` | tiempo UTC | |
| `medicion_id` | cadena o `null` | Contra cuál medición por cámara se compara |

Al leer se añaden `f0_camara_hz`, `diferencia_hz` (cámara menos referencia, con signo) y `diferencia_pct` (`100 · |diferencia_hz| / f0_hz`). Sin medición por cámara a menos de 10 minutos, los tres son `null` («no medido»).

### Informe

| Campo | Tipo | Notas |
|---|---|---|
| `evento_id` | cadena | |
| `generado_en` | tiempo UTC | |
| `redaccion` | enumeración | `claude` · `plantilla`; la pantalla dice cuál de los dos es |
| `demo_data` | booleano | Verdadero si algún renglón sale de datos sintéticos o del simulacro |
| `orden[]` | lista | Renglones del orden de inspección (los de `GET /api/eventos/{id}/prioridad`) más `porque`, la razón en lenguaje llano. Todas las cifras salen del cálculo |
| `texto` | cadena | Redacción en lenguaje llano. Nunca dice que un edificio es seguro, habitable o que va a colapsar |
| `aviso_tamizaje` | cadena | Texto fijo: «Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.» (`app.schemas.AVISO_TAMIZAJE`) |

Renglón del orden de inspección: `prioridad`, `edificio_id`, `nombre`, `tipo_uso`, `demo_data`, `color` (`rojo` o `amarillo`), `texto`, `caida_pct`, `u_pct`, `f_base_hz`, `incertidumbre_base_hz`, `f_actual_hz`, `incertidumbre_actual_hz`. Orden: rojo antes que amarillo; dentro del mismo color, mayor caída primero; en empate, `hospital`, `escuela`, `vivienda`, `otro`.

## 3. Rutas

### `GET /api/edificios`

Lista de edificios, cada uno con su `estado`. Parámetro opcional `demo_data=true|false` para filtrar (con `false` devuelve solo los que no son del simulacro). Responde 200 con una lista, vacía si no hay ninguno.

<!-- esquema: lista de Edificio -->
```json
[
  {
    "nombre": "Torre de prueba · maqueta",
    "tipo_uso": "otro",
    "pisos": 3,
    "lat": 19.4326,
    "lon": -99.1332,
    "es_maqueta": true,
    "demo_data": true,
    "id": "edi-prueba-a",
    "linea_base_id": "med-sana",
    "estado": {
      "edificio_id": "edi-prueba-a",
      "color": "rojo",
      "caida_pct": 19.0,
      "u_pct": 1.7,
      "texto": "Revisar primero",
      "nota": null,
      "prioridad": 1,
      "calculado_con": {
        "linea_base_id": "med-sana",
        "medicion_id": "med-danada"
      }
    }
  }
]
```

### `POST /api/edificios`

Crea un edificio. Cuerpo: `EdificioNuevo` (`es_maqueta` y `demo_data` son `false` si faltan).

<!-- esquema: EdificioNuevo -->
```json
{
  "nombre": "Torre de prueba · maqueta",
  "tipo_uso": "otro",
  "pisos": 3,
  "lat": 19.4326,
  "lon": -99.1332,
  "es_maqueta": true,
  "demo_data": true
}
```

Responde 201 con el Edificio creado, en gris «Sin línea base»:

<!-- esquema: Edificio -->
```json
{
  "nombre": "Torre de prueba · maqueta",
  "tipo_uso": "otro",
  "pisos": 3,
  "lat": 19.4326,
  "lon": -99.1332,
  "es_maqueta": true,
  "demo_data": true,
  "id": "edi-prueba-a",
  "linea_base_id": null,
  "estado": {
    "edificio_id": "edi-prueba-a",
    "color": "gris",
    "caida_pct": null,
    "u_pct": null,
    "texto": "Sin línea base",
    "nota": null,
    "prioridad": null,
    "calculado_con": {
      "linea_base_id": null,
      "medicion_id": null
    }
  }
}
```

### `GET /api/edificios/{id}`

El edificio con su historial de mediciones. 404 si no existe. En el ejemplo el espectro va recortado a cinco puntos; el real trae toda la banda.

<!-- esquema: EdificioDetalle -->
```json
{
  "nombre": "Torre de prueba · maqueta",
  "tipo_uso": "otro",
  "pisos": 3,
  "lat": 19.4326,
  "lon": -99.1332,
  "es_maqueta": true,
  "demo_data": true,
  "id": "edi-prueba-a",
  "linea_base_id": "med-sana",
  "estado": {
    "edificio_id": "edi-prueba-a",
    "color": "verde",
    "caida_pct": 0.0,
    "u_pct": 1.7,
    "texto": "Sin cambio medible",
    "nota": null,
    "prioridad": null,
    "calculado_con": {
      "linea_base_id": "med-sana",
      "medicion_id": "med-sana"
    }
  },
  "mediciones": [
    {
      "edificio_id": "edi-prueba-a",
      "tomada_en": "2026-12-12T08:00:00Z",
      "origen": "sintetico",
      "demo_data": true,
      "fps_real": 30.0,
      "jitter_ms": 2.4,
      "duracion_s": 20.0,
      "golpes_validos": 5,
      "f0_hz": 4.2,
      "incertidumbre_hz": 0.05,
      "calidad": 0.91,
      "aceptada": true,
      "motivo_rechazo": null,
      "f0_cruda_hz": 1.3,
      "por_piso": [
        {
          "piso": 1,
          "f_hz": 4.2,
          "amplitud_px": 0.4
        },
        {
          "piso": 2,
          "f_hz": 4.2,
          "amplitud_px": 0.9
        },
        {
          "piso": 3,
          "f_hz": 4.2,
          "amplitud_px": 1.5
        }
      ],
      "espectro": {
        "frecuencias_hz": [
          0.5,
          1.25,
          3.5,
          4.25,
          12.0
        ],
        "cruda": [
          0.069,
          0.9515,
          0.0235,
          0.1226,
          0.0104
        ],
        "compensada": [
          0.0116,
          0.0126,
          0.0539,
          0.91,
          0.0104
        ]
      },
      "camara": {
        "movimiento_px": 2.7668,
        "rotacion_grados": 0.4167,
        "residuo_px": 0.0277,
        "f_camara_hz": 1.3,
        "decision": "compensada",
        "explicacion": "La cámara se movió 2.77 px a 1.3 Hz y se corrigió: tras restar su movimiento quedan 0.03 px en las referencias."
      },
      "id": "med-sana",
      "evento_id": null
    }
  ]
}
```

### `POST /api/edificios/{id}/linea-base`

Fija la línea base. Cuerpo:

<!-- esquema: LineaBaseEntrada -->
```json
{
  "medicion_id": "med-sana"
}
```

Responde 200 con el Edificio y su estado recalculado. 404 si el edificio o la medición no existen; 409 si la medición no es aceptada o es de otro edificio. Publica `estado` por SSE.

<!-- esquema: Edificio -->
```json
{
  "nombre": "Torre de prueba · maqueta",
  "tipo_uso": "otro",
  "pisos": 3,
  "lat": 19.4326,
  "lon": -99.1332,
  "es_maqueta": true,
  "demo_data": true,
  "id": "edi-prueba-a",
  "linea_base_id": "med-sana",
  "estado": {
    "edificio_id": "edi-prueba-a",
    "color": "verde",
    "caida_pct": 0.0,
    "u_pct": 1.7,
    "texto": "Sin cambio medible",
    "nota": null,
    "prioridad": null,
    "calculado_con": {
      "linea_base_id": "med-sana",
      "medicion_id": "med-sana"
    }
  }
}
```

### `POST /api/mediciones`

La envía un nodo (`python -m pulso.nodo`) o la guarda el nodo local. Cuerpo: `MedicionEntrada`, es decir, una Medicion sin `id` ni `evento_id`.

<!-- esquema: MedicionEntrada -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:00:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 5,
  "f0_hz": 4.2,
  "incertidumbre_hz": 0.05,
  "calidad": 0.91,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 4.2,
      "amplitud_px": 0.4
    },
    {
      "piso": 2,
      "f_hz": 4.2,
      "amplitud_px": 0.9
    },
    {
      "piso": 3,
      "f_hz": 4.2,
      "amplitud_px": 1.5
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      1.25,
      3.5,
      4.25,
      12.0
    ],
    "cruda": [
      0.069,
      0.9515,
      0.0235,
      0.1226,
      0.0104
    ],
    "compensada": [
      0.0116,
      0.0126,
      0.0539,
      0.91,
      0.0104
    ]
  },
  "camara": {
    "movimiento_px": 2.7668,
    "rotacion_grados": 0.4167,
    "residuo_px": 0.0277,
    "f_camara_hz": 1.3,
    "decision": "compensada",
    "explicacion": "La cámara se movió 2.77 px a 1.3 Hz y se corrigió: tras restar su movimiento quedan 0.03 px en las referencias."
  }
}
```

Responde 201 con la Medicion guardada. El servidor asigna `id` y `evento_id` (el evento abierto en ese momento, o `null`). 404 si el edificio no existe; 422 si no cumple el esquema (frecuencia no positiva, rechazada sin motivo, sintética sin `demo_data: true`, tiempo sin zona). Publica `medicion` y `estado` por SSE.

<!-- esquema: Medicion -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:12:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 5,
  "f0_hz": 3.4,
  "incertidumbre_hz": 0.05,
  "calidad": 0.87,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 3.4,
      "amplitud_px": 0.4
    },
    {
      "piso": 2,
      "f_hz": 3.4,
      "amplitud_px": 0.9
    },
    {
      "piso": 3,
      "f_hz": 3.4,
      "amplitud_px": 1.5
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      1.25,
      3.5,
      4.25,
      12.0
    ],
    "cruda": [
      0.0691,
      0.9518,
      0.1013,
      0.0182,
      0.0104
    ],
    "compensada": [
      0.0127,
      0.0148,
      0.7023,
      0.0402,
      0.0103
    ]
  },
  "camara": {
    "movimiento_px": 2.7682,
    "rotacion_grados": 0.4194,
    "residuo_px": 0.0424,
    "f_camara_hz": 1.3,
    "decision": "compensada",
    "explicacion": "La cámara se movió 2.77 px a 1.3 Hz y se corrigió: tras restar su movimiento quedan 0.04 px en las referencias."
  },
  "id": "med-danada",
  "evento_id": "evt-prueba"
}
```

Una medición rechazada también se guarda, con `aceptada: false` y su motivo; no cambia el color:

<!-- esquema: Medicion -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:10:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 2,
  "f0_hz": null,
  "incertidumbre_hz": null,
  "calidad": 0.21,
  "aceptada": false,
  "motivo_rechazo": "Solo se detectaron 2 golpes válidos; se necesitan al menos 3.",
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": null,
      "amplitud_px": 0.1
    },
    {
      "piso": 2,
      "f_hz": null,
      "amplitud_px": 0.2
    },
    {
      "piso": 3,
      "f_hz": null,
      "amplitud_px": 0.3
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      1.25,
      3.5,
      4.25,
      12.0
    ],
    "cruda": [
      0.0688,
      0.9512,
      0.0186,
      0.0232,
      0.0104
    ],
    "compensada": [
      0.0101,
      0.0102,
      0.0135,
      0.082,
      0.01
    ]
  },
  "camara": {
    "movimiento_px": 2.7547,
    "rotacion_grados": 0.4206,
    "residuo_px": 0.0484,
    "f_camara_hz": 1.3,
    "decision": "compensada",
    "explicacion": "La cámara se movió 2.75 px a 1.3 Hz y se corrigió: tras restar su movimiento quedan 0.05 px en las referencias."
  },
  "id": "med-rechazada",
  "evento_id": "evt-prueba"
}
```

### `GET /api/eventos`

Lista de eventos, del más reciente al más antiguo. 200 con una lista, vacía si no hay.

<!-- esquema: lista de EventoSismico -->
```json
[
  {
    "nombre": "Sismo de prueba",
    "id": "evt-prueba",
    "iniciado_en": "2026-12-12T08:05:00Z",
    "cerrado_en": null
  }
]
```

### `POST /api/eventos`

Registra un sismo: abre un evento y todos los edificios con línea base pasan a gris «Pendiente de medir tras el sismo». Cuerpo:

<!-- esquema: EventoNuevo -->
```json
{
  "nombre": "Sismo de prueba"
}
```

Responde 201 con el evento abierto. 409 si ya hay uno abierto. Publica `evento` por SSE.

<!-- esquema: EventoSismico -->
```json
{
  "nombre": "Sismo de prueba",
  "id": "evt-prueba",
  "iniciado_en": "2026-12-12T08:05:00Z",
  "cerrado_en": null
}
```

### `GET /api/eventos/abierto`

Responde 200 con el evento abierto, o 200 con `null` si no hay ninguno (no es un error).

<!-- esquema: EventoSismico o null -->
```json
{
  "nombre": "Sismo de prueba",
  "id": "evt-prueba",
  "iniciado_en": "2026-12-12T08:05:00Z",
  "cerrado_en": null
}
```

### `POST /api/eventos/{id}/cerrar`

Sin cuerpo. Responde 200 con el evento cerrado. 404 si no existe; 409 si ya estaba cerrado. Publica `evento` por SSE.

<!-- esquema: EventoSismico -->
```json
{
  "nombre": "Sismo de prueba",
  "id": "evt-prueba",
  "iniciado_en": "2026-12-12T08:05:00Z",
  "cerrado_en": "2026-12-12T09:00:00Z"
}
```

### `GET /api/eventos/{id}/prioridad`

Orden de inspección del evento. `orden[]` trae solo rojos y amarillos, calculados con la línea base de cada edificio y su última medición aceptada tomada dentro del evento. `sin_medir[]` trae los edificios sin medición aceptada en el evento («sin medir después del sismo»). Los verdes y los no concluyentes no aparecen en ninguna de las dos listas. 404 si el evento no existe.

<!-- esquema: Prioridad -->
```json
{
  "evento_id": "evt-prueba",
  "orden": [
    {
      "prioridad": 1,
      "edificio_id": "edi-prueba-a",
      "nombre": "Torre de prueba · maqueta",
      "tipo_uso": "otro",
      "demo_data": true,
      "color": "rojo",
      "texto": "Revisar primero",
      "caida_pct": 19.0,
      "u_pct": 1.7,
      "f_base_hz": 4.2,
      "incertidumbre_base_hz": 0.05,
      "f_actual_hz": 3.4,
      "incertidumbre_actual_hz": 0.05
    }
  ],
  "sin_medir": [
    {
      "edificio_id": "edi-prueba-b",
      "nombre": "Torre de prueba B · maqueta",
      "tipo_uso": "otro",
      "demo_data": true
    }
  ]
}
```

### `GET /api/eventos/{id}/informe`

El último informe generado para el evento. 404 si el evento no existe o si aún no se ha generado ninguno.

<!-- esquema: Informe -->
```json
{
  "evento_id": "evt-prueba",
  "generado_en": "2026-12-12T08:15:00Z",
  "redaccion": "plantilla",
  "demo_data": true,
  "orden": [
    {
      "prioridad": 1,
      "edificio_id": "edi-prueba-a",
      "nombre": "Torre de prueba · maqueta",
      "tipo_uso": "otro",
      "demo_data": true,
      "color": "rojo",
      "texto": "Revisar primero",
      "caida_pct": 19.0,
      "u_pct": 1.7,
      "f_base_hz": 4.2,
      "incertidumbre_base_hz": 0.05,
      "f_actual_hz": 3.4,
      "incertidumbre_actual_hz": 0.05,
      "porque": "Su frecuencia natural bajó 19.0 % respecto a su línea base (de 4.2 Hz a 3.4 Hz), más que la incertidumbre de la medición (1.7 %)."
    }
  ],
  "texto": "Orden de inspección sugerido tras «Sismo de prueba»: 1 edificio por revisar primero. Los umbrales de 5 % y 15 % son umbrales de demostración, sin calibrar. Datos sintéticos de prueba.",
  "aviso_tamizaje": "Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural."
}
```

### `POST /api/eventos/{id}/informe`

Sin cuerpo. Genera el informe con el orden de inspección del cálculo y responde 201 con él (misma forma que el `GET`). `redaccion` es `plantilla` sin llave, sin red o con `DEMO_MODE=on`. 404 si el evento no existe. Un evento sin mediciones devuelve un informe que lo dice, no uno con ceros:

<!-- esquema: Informe -->
```json
{
  "evento_id": "evt-prueba",
  "generado_en": "2026-12-12T08:06:00Z",
  "redaccion": "plantilla",
  "demo_data": false,
  "orden": [],
  "texto": "Todavía no hay mediciones aceptadas posteriores a «Sismo de prueba». No hay orden de inspección que proponer: falta tomar el pulso de los edificios.",
  "aviso_tamizaje": "Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural."
}
```

### `GET /api/edificios/{id}/referencias`

Referencias del edificio, de la más reciente a la más antigua, cada una con su comparación contra la cámara. 404 si el edificio no existe. En el ejemplo, la segunda no tiene medición cercana.

<!-- esquema: lista de ReferenciaComparada -->
```json
[
  {
    "id": "ref-prueba",
    "edificio_id": "edi-prueba-a",
    "instrumento": "acelerómetro (valor sintético de prueba)",
    "f0_hz": 4.18,
    "tomada_en": "2026-12-12T08:01:00Z",
    "medicion_id": "med-sana",
    "f0_camara_hz": 4.2,
    "diferencia_hz": 0.02,
    "diferencia_pct": 0.5
  },
  {
    "id": "ref-prueba-2",
    "edificio_id": "edi-prueba-a",
    "instrumento": "acelerómetro (valor sintético de prueba)",
    "f0_hz": 4.18,
    "tomada_en": "2026-12-12T10:30:00Z",
    "medicion_id": null,
    "f0_camara_hz": null,
    "diferencia_hz": null,
    "diferencia_pct": null
  }
]
```

### `POST /api/edificios/{id}/referencias`

Registra una referencia capturada por un humano. Cuerpo JSON con `instrumento` y **exactamente uno** de `f0_hz` (el valor leído) o `csv_texto` (el CSV de aceleración como texto, con columnas de tiempo y aceleración, como lo exporta phyphox; el servidor calcula su frecuencia). `tomada_en` y `medicion_id` son opcionales: si faltan, el servidor pone la hora de recepción y busca la medición por cámara más cercana.

<!-- esquema: ReferenciaNueva -->
```json
{
  "instrumento": "acelerómetro (valor sintético de prueba)",
  "f0_hz": 4.18,
  "csv_texto": null,
  "tomada_en": "2026-12-12T08:01:00Z",
  "medicion_id": null
}
```

Responde 201 con la Referencia. 404 si el edificio no existe; 422 si faltan o sobran `f0_hz` / `csv_texto`, o si el CSV no tiene columnas reconocibles (con el motivo).

<!-- esquema: Referencia -->
```json
{
  "id": "ref-prueba",
  "edificio_id": "edi-prueba-a",
  "instrumento": "acelerómetro (valor sintético de prueba)",
  "f0_hz": 4.18,
  "tomada_en": "2026-12-12T08:01:00Z",
  "medicion_id": "med-sana"
}
```

### `GET /api/nodo/estado`

Las cuatro rutas `/api/nodo/…` solo existen con `NODO_LOCAL=on`; apagado responden 404 con `detail` «El nodo local está apagado (NODO_LOCAL=off).».

Dice si la cámara, la luz y los cuadros por segundo alcanzan. `fuente` es `archivo` cuando el nodo usa un video grabado (`FUENTE_ARCHIVO`, plan B) y entonces `grabada_en` trae su fecha si se conoce. `fps_suficiente` es `fps_real ≥ 25`. `zonas` es `null` hasta que se marcan. `avisos[]` son frases en español para el operador. `ultimo_error` explica por qué no terminó la última medición, si falló antes de producir una Medicion.

<!-- esquema: NodoEstado -->
```json
{
  "camara_disponible": true,
  "fuente": "camara",
  "grabada_en": null,
  "ancho_px": 1280,
  "alto_px": 720,
  "fps_real": 30.0,
  "fps_suficiente": true,
  "luz_suficiente": true,
  "zonas": {
    "pisos": [
      {
        "x": 560,
        "y": 420,
        "ancho": 160,
        "alto": 60,
        "n": 1
      },
      {
        "x": 560,
        "y": 300,
        "ancho": 160,
        "alto": 60,
        "n": 2
      },
      {
        "x": 560,
        "y": 180,
        "ancho": 160,
        "alto": 60,
        "n": 3
      }
    ],
    "referencias": [
      {
        "x": 120,
        "y": 520,
        "ancho": 120,
        "alto": 80
      },
      {
        "x": 1040,
        "y": 520,
        "ancho": 120,
        "alto": 80
      },
      {
        "x": 1040,
        "y": 380,
        "ancho": 120,
        "alto": 80
      }
    ]
  },
  "midiendo": false,
  "edificio_id": null,
  "avisos": [],
  "ultimo_error": null
}
```

### `GET /api/nodo/cuadro.jpg`

Un cuadro actual de la cámara para marcar las zonas. Responde 200 con `Content-Type: image/jpeg` y `Cache-Control: no-store`; no tiene cuerpo JSON. Sus dimensiones son `ancho_px` × `alto_px` de `GET /api/nodo/estado`, y las Zonas van en esos pixeles. Solo se entrega a peticiones de la misma máquina (403 a cualquier otra) y no se guarda. 503 si no hay cámara. Ejemplo de error:

```json
{"detail": "El cuadro de la cámara solo se entrega a esta misma máquina."}
```

### `PUT /api/nodo/zonas`

Guarda las zonas. Cuerpo: `Zonas`. Responde 200 con las zonas guardadas. 422 si no hay al menos un piso y tres referencias, si se repite un número de piso o si un rectángulo no tiene tamaño.

<!-- esquema: Zonas -->
```json
{
  "pisos": [
    {
      "x": 560,
      "y": 420,
      "ancho": 160,
      "alto": 60,
      "n": 1
    },
    {
      "x": 560,
      "y": 300,
      "ancho": 160,
      "alto": 60,
      "n": 2
    },
    {
      "x": 560,
      "y": 180,
      "ancho": 160,
      "alto": 60,
      "n": 3
    }
  ],
  "referencias": [
    {
      "x": 120,
      "y": 520,
      "ancho": 120,
      "alto": 80
    },
    {
      "x": 1040,
      "y": 520,
      "ancho": 120,
      "alto": 80
    },
    {
      "x": 1040,
      "y": 380,
      "ancho": 120,
      "alto": 80
    }
  ]
}
```

### `POST /api/nodo/medir`

Arranca una medición en segundo plano. Cuerpo (`duracion_s` es 20 y `como_linea_base` es `false` si faltan):

<!-- esquema: NodoMedir -->
```json
{
  "edificio_id": "edi-prueba-a",
  "duracion_s": 20.0,
  "como_linea_base": true
}
```

Responde 202 de inmediato. 404 si el edificio no existe; 409 si ya hay una medición en curso o si aún no hay zonas. Durante la medición el servidor publica `nodo_progreso`; al terminar guarda la Medicion y publica `medicion` y `estado`. Con `como_linea_base: true`, una medición aceptada queda además como línea base del edificio.

<!-- esquema: NodoMedirRespuesta -->
```json
{
  "edificio_id": "edi-prueba-a",
  "duracion_s": 20.0,
  "como_linea_base": true,
  "midiendo": true,
  "iniciada_en": "2026-12-12T08:00:00Z"
}
```

### `GET /api/stream`

Eventos enviados por el servidor (`Content-Type: text/event-stream`). Cada mensaje lleva `id`, `event` y `data` con un objeto JSON en una sola línea:

```text
id: 42
event: estado
data: {"edificio_id": "edi-prueba-a", "color": "rojo", …}

```

Cada 15 s sin mensajes el servidor manda un latido como comentario (`: latido`), que el cliente ignora. `id` es un entero creciente; al reconectar, el navegador envía `Last-Event-ID` y el servidor no repite mensajes ya entregados. Los mensajes perdidos durante un corte no se reenvían: tras reconectar, el cliente vuelve a pedir `GET /api/edificios` y `GET /api/eventos/abierto`.

## 4. Eventos de `GET /api/stream`

### Evento `medicion`

Una Medicion recién guardada, aceptada o rechazada. `data` es la Medicion completa.

<!-- esquema: Medicion -->
```json
{
  "edificio_id": "edi-prueba-a",
  "tomada_en": "2026-12-12T08:00:00Z",
  "origen": "sintetico",
  "demo_data": true,
  "fps_real": 30.0,
  "jitter_ms": 2.4,
  "duracion_s": 20.0,
  "golpes_validos": 5,
  "f0_hz": 4.2,
  "incertidumbre_hz": 0.05,
  "calidad": 0.91,
  "aceptada": true,
  "motivo_rechazo": null,
  "f0_cruda_hz": 1.3,
  "por_piso": [
    {
      "piso": 1,
      "f_hz": 4.2,
      "amplitud_px": 0.4
    },
    {
      "piso": 2,
      "f_hz": 4.2,
      "amplitud_px": 0.9
    },
    {
      "piso": 3,
      "f_hz": 4.2,
      "amplitud_px": 1.5
    }
  ],
  "espectro": {
    "frecuencias_hz": [
      0.5,
      1.25,
      3.5,
      4.25,
      12.0
    ],
    "cruda": [
      0.069,
      0.9515,
      0.0235,
      0.1226,
      0.0104
    ],
    "compensada": [
      0.0116,
      0.0126,
      0.0539,
      0.91,
      0.0104
    ]
  },
  "camara": {
    "movimiento_px": 2.7668,
    "rotacion_grados": 0.4167,
    "residuo_px": 0.0277,
    "f_camara_hz": 1.3,
    "decision": "compensada",
    "explicacion": "La cámara se movió 2.77 px a 1.3 Hz y se corrigió: tras restar su movimiento quedan 0.03 px en las referencias."
  },
  "id": "med-sana",
  "evento_id": null
}
```

### Evento `estado`

El Estado recalculado de un edificio (tras guardar una medición o fijar una línea base). `data` es un Estado; el cliente lo pone en el edificio con ese `edificio_id`. Si llega un `estado` de un edificio que el cliente no conoce, vuelve a pedir `GET /api/edificios`.

<!-- esquema: Estado -->
```json
{
  "edificio_id": "edi-prueba-a",
  "color": "rojo",
  "caida_pct": 19.0,
  "u_pct": 1.7,
  "texto": "Revisar primero",
  "nota": null,
  "prioridad": 1,
  "calculado_con": {
    "linea_base_id": "med-sana",
    "medicion_id": "med-danada"
  }
}
```

### Evento `evento`

Se abrió o se cerró un evento sísmico. `data` es el EventoSismico (`cerrado_en: null` si se acaba de abrir). Al recibirlo, el cliente vuelve a pedir `GET /api/edificios`, porque el estado de todos cambia a la vez.

<!-- esquema: EventoSismico -->
```json
{
  "nombre": "Sismo de prueba",
  "id": "evt-prueba",
  "iniciado_en": "2026-12-12T08:05:00Z",
  "cerrado_en": null
}
```

### Evento `nodo_progreso`

Varias veces por segundo mientras el nodo local mide. No se guarda.

| Campo | Tipo | Notas |
|---|---|---|
| `t_s` | número ≥ 0 | Segundos desde el inicio de la medición |
| `por_piso_px[]` | lista de números | Desplazamiento horizontal de cada piso, relativo y compensado; el piso 1 primero |
| `cruda_px` | número | Desplazamiento horizontal del piso más alto sin compensar la cámara |
| `golpes_detectados` | entero ≥ 0 | |
| `restante_s` | número ≥ 0 | Segundos que faltan |

<!-- esquema: NodoProgreso -->
```json
{
  "t_s": 3.2,
  "por_piso_px": [
    0.12,
    -0.31,
    0.58
  ],
  "cruda_px": 2.4,
  "golpes_detectados": 1,
  "restante_s": 16.8
}
```

## 5. Rutas fuera de `IDEA.md` §6

`POST /api/simulacro/encender` y `POST /api/simulacro/apagar` (simulacro de ciudad) no cambian ninguna forma de este contrato: sus edificios y mediciones usan los mismos esquemas con `demo_data: true`.
