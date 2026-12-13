# Formas de lo que ve la cámara

Contrato para guardar **qué forma y qué posición** tenía cada zona que se midió: la foto de
referencia, un contorno por zona y la trayectoria de su centroide durante la medición. Lo
cumple cualquier nodo: la laptop con el respaldo de OpenCV (`pulso/formas.py`) o un nodo de
campo (por ejemplo una Jetson) con el modelo de segmentación que elija.

Este documento es una **extensión** de `docs/CONTRATO.md` (PU-037). Los esquemas viven en
`app/services/formas.py` (`FormasEntrada`, `Formas`) hasta que el dueño del contrato los
incorpore. La comparación de modelos que lo sustenta está en `docs/spikes/formas.md`.

## 1. Qué se guarda y para qué

1. **Antes de medir** el nodo toma una **foto de referencia**: el primer cuadro de la medición.
2. **Por cada zona** (cada piso y cada referencia) guarda un **contorno**: un polígono en
   pixeles de esa foto, con su `zona_id`, su `tipo`, su área, su centroide y su caja.
3. **Durante la medición** guarda, por zona, la **trayectoria del centroide**, submuestreada
   a 10 puntos por segundo como máximo, para reproducir el movimiento en pantalla.

Las formas son **para dibujar**. No cambian ningún número de la medición.

### La frecuencia no sale del contorno

La frecuencia sale del seguimiento subpixel de puntos **dentro** de cada zona
(`pulso.seguimiento`, Lucas-Kanade), con la cámara compensada, igual que antes de este
contrato. El borde de una máscara se mueve de pixel en pixel y, con una sola posición por
zona, no permite quitar el giro de la cámara. Medido en esta tarea sobre el video sintético
«sano» (torre a 4.2 Hz con 1.5 px, cámara moviéndose 4 px a 1.3 Hz), con
`scripts/probar_formas.py` y comprobado en `pulso/tests/test_formas.py`:

| De dónde sale la frecuencia | Frecuencia | Error contra 4.2 Hz |
|---|---|---|
| Puntos seguidos dentro de cada zona (lo que usa el motor) | 4.2042 Hz | 0.0042 Hz |
| Solo el borde de la máscara de cada zona (umbral, OpenCV) | 1.2990 Hz | 2.9010 Hz |

El borde reporta la frecuencia de la cámara, no la de la torre. Con la cámara quieta y la
torre moviéndose 0.3 px, el borde no entrega ninguna frecuencia (0 golpes válidos) y los
puntos dan 4.1995 Hz. Por eso un nodo **no debe** calcular `f0_hz` a partir de contornos o
máscaras, sea cual sea el modelo que los produzca (los números de la máscara de SAM 2.1
están en `docs/spikes/formas.md`). La trayectoria guardada tampoco sirve para calcular: a
10 puntos por segundo todo lo que pase de 5 Hz se pliega.

## 2. Unidades y sistema de coordenadas

- Todo va en **pixeles de la foto de referencia** (`foto.ancho_px` × `foto.alto_px`). Si el
  nodo procesa a otra resolución, convierte antes de enviar.
- Origen en la esquina superior izquierda. `x` crece hacia la derecha y `y` hacia abajo.
  El centro del primer pixel es (0, 0), como en OpenCV; el del último, (ancho − 1, alto − 1).
- Las coordenadas son decimales (se envían con 2 o 3 cifras). Ninguna es negativa ni pasa
  del tamaño de la foto.
- `area_px2` en pixeles cuadrados. `t_s` en segundos desde el primer cuadro de la medición
  (la foto de referencia es `t_s = 0`). Tiempos absolutos en ISO 8601 UTC.
- No hay milímetros ni escala: como en el resto del contrato, el movimiento va en pixeles.

## 3. Campos

### `foto`
| Campo | Tipo | Notas |
|---|---|---|
| `ancho_px`, `alto_px` | entero > 0 | Tamaño de la foto de referencia |
| `tomada_en` | tiempo UTC o `null` | Cuándo se tomó |
| `disponible` | booleano | Solo al leer: hay imagen guardada en esta máquina |
| `url` | texto o `null` | Solo al leer: `/api/mediciones/{id}/referencia.jpg` si `disponible` |

### `contornos[]` (uno por zona, al menos uno)
| Campo | Tipo | Notas |
|---|---|---|
| `zona_id` | texto | Único en la medición. El respaldo usa `piso-<n>` y `referencia-<k>` (k desde 1, en el orden de `Zonas.referencias`). Minúsculas, números y guiones |
| `tipo` | `piso` · `referencia` | |
| `piso` | entero ≥ 1 o `null` | El `n` del piso (1 es el más bajo); `null` en una referencia |
| `puntos_px` | lista de `[x, y]` | Polígono **cerrado**: de 3 a 64 vértices; el último se une con el primero, que **no** se repite |
| `area_px2` | número > 0 | Área del polígono |
| `centroide` | `{x_px, y_px}` | Centroide del área del polígono |
| `caja` | `{x, y, ancho, alto}` | Enteros; el rectángulo que encierra al polígono (misma forma que una zona) |
| `metodo` | `grabcut` · `umbral` · `rectangulo` · `modelo` | Cómo se obtuvo. `rectangulo`: no se pudo separar nada y se devolvió la zona marcada. `modelo`: lo hizo el modelo que declara `modelo` |

El servidor comprueba que `area_px2`, `centroide` y `caja` correspondan al polígono
(tolerancia de 1 px y 2 % del área) y responde 422 si no cuadran.

### `trayectorias[]` (una por zona como máximo; puede faltar)
| Campo | Tipo | Notas |
|---|---|---|
| `zona_id` | texto | Debe existir en `contornos` |
| `perdida` | booleano | `true` si la zona perdió sus puntos; entonces las tres listas van vacías |
| `t_s` | lista de números | Creciente, con **al menos 0.1 s entre puntos** (10 puntos por segundo como máximo). Más densa: 422 |
| `x_px`, `y_px` | listas del mismo largo | Posición del centroide en cada `t_s`, en pixeles de la foto |

La trayectoria es la posición **tal como se ve en la imagen**: incluye el movimiento de la
cámara. El primer punto coincide con `centroide`. Se obtiene sumando al centroide el
desplazamiento promedio de los puntos seguidos en la zona (subpixel), no moviendo el borde.
Para ver solo la torre, la pantalla resta la trayectoria de las referencias; cualquier
ampliación del movimiento en pantalla debe decir su factor.

### Lo demás
| Campo | Tipo | Notas |
|---|---|---|
| `medicion_id` | texto | La medición ya guardada (`POST /api/mediciones` o el nodo local) a la que pertenecen |
| `modelo` | texto | Quién hizo los contornos: `opencv-grabcut` (respaldo) o el nombre que declare el nodo, por ejemplo `sam2.1-hiera-tiny` |
| `referencia_jpg_base64` | texto o `null` | Solo al enviar. Ver §5 |
| `edificio_id`, `demo_data`, `guardada_en` | | Solo al leer. `demo_data` es el de la medición |

## 4. Rutas

### `PUT /api/nodo/formas`
Guarda (o reemplaza) las formas de una medición. Cuerpo: `FormasEntrada`. Responde 200 con
`Formas`. No depende de `NODO_LOCAL`: también la usa un nodo de campo.

- 404 si la medición no existe.
- 422 si un contorno se sale de la foto, no cuadra con sus medidas, se repite un `zona_id`,
  una trayectoria no corresponde a ningún contorno o trae más de 10 puntos por segundo, o
  la imagen no es un JPEG.
- 403 si el cuerpo trae `referencia_jpg_base64` y quien lo envía no está en la misma máquina
  que el servidor (§5). El mismo cuerpo sin ese campo se acepta.

Ejemplo de cuerpo. Los contornos son los que produce el respaldo de OpenCV sobre el primer
cuadro del video sintético «sano» (320 × 240); las trayectorias están cortadas a sus
primeros 6 puntos y la imagen es un JPEG de 1 × 1 para que el ejemplo quepa aquí:

```json
{
  "medicion_id": "med-3f9a1c2b7d10",
  "modelo": "opencv-grabcut",
  "foto": {
    "ancho_px": 320,
    "alto_px": 240,
    "tomada_en": "2026-12-12T08:00:00Z"
  },
  "contornos": [
    {
      "zona_id": "piso-1",
      "tipo": "piso",
      "piso": 1,
      "puntos_px": [[123.0, 146.0], [122.0, 188.0], [197.0, 188.0], [196.0, 184.0], [196.0, 160.0], [197.0, 159.0], [197.0, 155.0], [195.0, 150.0], [195.0, 146.0]],
      "area_px2": 3089.5,
      "centroide": {"x_px": 159.28, "y_px": 167.07},
      "caja": {"x": 122, "y": 146, "ancho": 75, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "piso-2",
      "tipo": "piso",
      "piso": 2,
      "puntos_px": [[122.0, 105.0], [122.0, 128.0], [179.0, 128.0], [179.0, 124.0], [182.0, 121.0], [182.0, 118.0], [184.0, 116.0], [176.0, 107.0], [176.0, 100.0], [178.0, 98.0], [178.0, 96.0], [169.0, 91.0], [169.0, 86.0], [140.0, 86.0], [140.0, 88.0], [137.0, 92.0], [129.0, 99.0], [124.0, 101.0], [124.0, 103.0]],
      "area_px2": 2126.0,
      "centroide": {"x_px": 151.69, "y_px": 109.19},
      "caja": {"x": 122, "y": 86, "ancho": 62, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "piso-3",
      "tipo": "piso",
      "piso": 3,
      "puntos_px": [[122.0, 26.0], [123.0, 28.0], [123.0, 43.0], [124.0, 44.0], [124.0, 50.0], [123.0, 51.0], [124.0, 68.0], [176.0, 68.0], [179.0, 66.0], [184.0, 66.0], [186.0, 68.0], [190.0, 68.0], [190.0, 66.0], [188.0, 64.0], [189.0, 57.0], [191.0, 55.0], [194.0, 39.0], [197.0, 37.0], [197.0, 35.0], [195.0, 33.0], [195.0, 26.0]],
      "area_px2": 2884.0,
      "centroide": {"x_px": 157.79, "y_px": 46.4},
      "caja": {"x": 122, "y": 26, "ancho": 75, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-1",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[16.0, 168.0], [16.0, 205.0], [66.0, 205.0], [66.0, 168.0]],
      "area_px2": 1850.0,
      "centroide": {"x_px": 41.0, "y_px": 186.5},
      "caja": {"x": 16, "y": 168, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-2",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[253.0, 172.0], [253.0, 176.0], [255.0, 178.0], [255.0, 187.0], [253.0, 189.0], [253.0, 196.0], [257.0, 199.0], [257.0, 205.0], [303.0, 205.0], [303.0, 168.0], [298.0, 170.0], [286.0, 170.0], [284.0, 168.0], [261.0, 168.0], [258.0, 171.0]],
      "area_px2": 1745.0,
      "centroide": {"x_px": 278.71, "y_px": 186.82},
      "caja": {"x": 253, "y": 168, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-3",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[16.0, 77.0], [16.0, 114.0], [64.0, 114.0], [66.0, 112.0], [66.0, 84.0], [65.0, 83.0], [62.0, 83.0], [58.0, 79.0], [56.0, 79.0], [54.0, 77.0]],
      "area_px2": 1801.5,
      "centroide": {"x_px": 40.44, "y_px": 95.89},
      "caja": {"x": 16, "y": 77, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-4",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[253.0, 85.0], [253.0, 109.0], [255.0, 111.0], [255.0, 114.0], [303.0, 114.0], [303.0, 77.0], [276.0, 77.0], [274.0, 79.0], [271.0, 79.0], [264.0, 86.0], [257.0, 87.0], [255.0, 85.0]],
      "area_px2": 1695.0,
      "centroide": {"x_px": 279.54, "y_px": 96.68},
      "caja": {"x": 253, "y": 77, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    }
  ],
  "trayectorias": [
    {
      "zona_id": "piso-1",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [159.28, 162.057, 163.132, 161.058, 158.039, 155.64],
      "y_px": [167.07, 167.412, 166.704, 165.084, 164.224, 164.653]
    },
    {
      "zona_id": "piso-2",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [151.69, 154.648, 155.702, 153.349, 150.089, 147.623],
      "y_px": [109.19, 109.508, 108.802, 107.225, 106.416, 106.865]
    },
    {
      "zona_id": "piso-3",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [157.79, 160.919, 161.952, 159.34, 155.841, 153.297],
      "y_px": [46.4, 46.733, 46.03, 44.416, 43.584, 44.017]
    },
    {
      "zona_id": "referencia-1",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [41.0, 43.74, 44.813, 42.811, 39.852, 37.477],
      "y_px": [186.5, 186.486, 185.808, 184.747, 184.399, 184.988]
    },
    {
      "zona_id": "referencia-2",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [278.71, 281.436, 282.522, 280.52, 277.574, 275.206],
      "y_px": [186.82, 187.492, 186.746, 184.627, 183.341, 183.624]
    },
    {
      "zona_id": "referencia-3",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [40.44, 43.436, 44.479, 42.082, 38.77, 36.296],
      "y_px": [95.89, 95.869, 95.19, 94.138, 93.797, 94.379]
    },
    {
      "zona_id": "referencia-4",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [279.54, 282.535, 283.578, 281.174, 277.861, 275.377],
      "y_px": [96.68, 97.345, 96.605, 94.494, 93.213, 93.51]
    }
  ],
  "referencia_jpg_base64": "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACP/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AVN//2Q=="
}
```

### `GET /api/mediciones/{id}/formas`
Devuelve `Formas`. 404 si la medición no tiene formas guardadas. La imagen nunca viaja
aquí: solo `foto.disponible` y `foto.url`. Ejemplo de respuesta (la misma medición):

```json
{
  "medicion_id": "med-3f9a1c2b7d10",
  "edificio_id": "edi-torre-a",
  "demo_data": true,
  "guardada_en": "2026-12-12T08:00:21.512Z",
  "modelo": "opencv-grabcut",
  "foto": {
    "ancho_px": 320,
    "alto_px": 240,
    "tomada_en": "2026-12-12T08:00:00Z",
    "disponible": true,
    "url": "/api/mediciones/med-3f9a1c2b7d10/referencia.jpg"
  },
  "contornos": [
    {
      "zona_id": "piso-1",
      "tipo": "piso",
      "piso": 1,
      "puntos_px": [[123.0, 146.0], [122.0, 188.0], [197.0, 188.0], [196.0, 184.0], [196.0, 160.0], [197.0, 159.0], [197.0, 155.0], [195.0, 150.0], [195.0, 146.0]],
      "area_px2": 3089.5,
      "centroide": {"x_px": 159.28, "y_px": 167.07},
      "caja": {"x": 122, "y": 146, "ancho": 75, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "piso-2",
      "tipo": "piso",
      "piso": 2,
      "puntos_px": [[122.0, 105.0], [122.0, 128.0], [179.0, 128.0], [179.0, 124.0], [182.0, 121.0], [182.0, 118.0], [184.0, 116.0], [176.0, 107.0], [176.0, 100.0], [178.0, 98.0], [178.0, 96.0], [169.0, 91.0], [169.0, 86.0], [140.0, 86.0], [140.0, 88.0], [137.0, 92.0], [129.0, 99.0], [124.0, 101.0], [124.0, 103.0]],
      "area_px2": 2126.0,
      "centroide": {"x_px": 151.69, "y_px": 109.19},
      "caja": {"x": 122, "y": 86, "ancho": 62, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "piso-3",
      "tipo": "piso",
      "piso": 3,
      "puntos_px": [[122.0, 26.0], [123.0, 28.0], [123.0, 43.0], [124.0, 44.0], [124.0, 50.0], [123.0, 51.0], [124.0, 68.0], [176.0, 68.0], [179.0, 66.0], [184.0, 66.0], [186.0, 68.0], [190.0, 68.0], [190.0, 66.0], [188.0, 64.0], [189.0, 57.0], [191.0, 55.0], [194.0, 39.0], [197.0, 37.0], [197.0, 35.0], [195.0, 33.0], [195.0, 26.0]],
      "area_px2": 2884.0,
      "centroide": {"x_px": 157.79, "y_px": 46.4},
      "caja": {"x": 122, "y": 26, "ancho": 75, "alto": 42},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-1",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[16.0, 168.0], [16.0, 205.0], [66.0, 205.0], [66.0, 168.0]],
      "area_px2": 1850.0,
      "centroide": {"x_px": 41.0, "y_px": 186.5},
      "caja": {"x": 16, "y": 168, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-2",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[253.0, 172.0], [253.0, 176.0], [255.0, 178.0], [255.0, 187.0], [253.0, 189.0], [253.0, 196.0], [257.0, 199.0], [257.0, 205.0], [303.0, 205.0], [303.0, 168.0], [298.0, 170.0], [286.0, 170.0], [284.0, 168.0], [261.0, 168.0], [258.0, 171.0]],
      "area_px2": 1745.0,
      "centroide": {"x_px": 278.71, "y_px": 186.82},
      "caja": {"x": 253, "y": 168, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-3",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[16.0, 77.0], [16.0, 114.0], [64.0, 114.0], [66.0, 112.0], [66.0, 84.0], [65.0, 83.0], [62.0, 83.0], [58.0, 79.0], [56.0, 79.0], [54.0, 77.0]],
      "area_px2": 1801.5,
      "centroide": {"x_px": 40.44, "y_px": 95.89},
      "caja": {"x": 16, "y": 77, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    },
    {
      "zona_id": "referencia-4",
      "tipo": "referencia",
      "piso": null,
      "puntos_px": [[253.0, 85.0], [253.0, 109.0], [255.0, 111.0], [255.0, 114.0], [303.0, 114.0], [303.0, 77.0], [276.0, 77.0], [274.0, 79.0], [271.0, 79.0], [264.0, 86.0], [257.0, 87.0], [255.0, 85.0]],
      "area_px2": 1695.0,
      "centroide": {"x_px": 279.54, "y_px": 96.68},
      "caja": {"x": 253, "y": 77, "ancho": 50, "alto": 37},
      "metodo": "grabcut"
    }
  ],
  "trayectorias": [
    {
      "zona_id": "piso-1",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [159.28, 162.057, 163.132, 161.058, 158.039, 155.64],
      "y_px": [167.07, 167.412, 166.704, 165.084, 164.224, 164.653]
    },
    {
      "zona_id": "piso-2",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [151.69, 154.648, 155.702, 153.349, 150.089, 147.623],
      "y_px": [109.19, 109.508, 108.802, 107.225, 106.416, 106.865]
    },
    {
      "zona_id": "piso-3",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [157.79, 160.919, 161.952, 159.34, 155.841, 153.297],
      "y_px": [46.4, 46.733, 46.03, 44.416, 43.584, 44.017]
    },
    {
      "zona_id": "referencia-1",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [41.0, 43.74, 44.813, 42.811, 39.852, 37.477],
      "y_px": [186.5, 186.486, 185.808, 184.747, 184.399, 184.988]
    },
    {
      "zona_id": "referencia-2",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [278.71, 281.436, 282.522, 280.52, 277.574, 275.206],
      "y_px": [186.82, 187.492, 186.746, 184.627, 183.341, 183.624]
    },
    {
      "zona_id": "referencia-3",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [40.44, 43.436, 44.479, 42.082, 38.77, 36.296],
      "y_px": [95.89, 95.869, 95.19, 94.138, 93.797, 94.379]
    },
    {
      "zona_id": "referencia-4",
      "perdida": false,
      "t_s": [0.0, 0.1, 0.204, 0.331, 0.433, 0.566],
      "x_px": [279.54, 282.535, 283.578, 281.174, 277.861, 275.377],
      "y_px": [96.68, 97.345, 96.605, 94.494, 93.213, 93.51]
    }
  ]
}
```

### `GET /api/mediciones/{id}/referencia.jpg`
La foto de referencia en JPEG, con `Cache-Control: no-store`.

- 404 si la medición no tiene foto, **o si su edificio no es una maqueta**.
- 403 si quien la pide no está en la misma máquina (`127.0.0.1`, `::1`).

## 5. Excepción a la regla «solo números»

`docs/CONTRATO.md` dice: «**Solo números:** ninguna ruta recibe ni guarda video. El único
recurso con imagen es `GET /api/nodo/cuadro.jpg`, que solo se entrega a la misma máquina.»

Este contrato añade **una excepción**, y solo esta:

> La foto de referencia de una medición (un solo cuadro fijo, el primero) se guarda en disco
> **solo en la máquina del nodo**, **solo si el edificio es una maqueta** (`es_maqueta: true`),
> y se entrega por `GET /api/mediciones/{id}/referencia.jpg` **solo a esa misma máquina**.
> Para un edificio que no es maqueta no se guarda ninguna imagen y la ruta responde 404.
> Nunca se guarda ni se envía video, y la imagen nunca viaja dentro de un JSON de lectura.

Cómo se cumple en el código (`app/services/formas.py`, `app/routers/formas.py`):

- `PUT /api/nodo/formas` acepta la imagen únicamente desde la misma máquina (403 si llega
  por la red). Un nodo de campo que mide en otra máquina envía sus contornos y trayectorias
  **sin** imagen; su foto se queda en su disco.
- Si el edificio no es maqueta, la imagen recibida se descarta sin escribirla y se borra la
  que hubiera; los contornos y trayectorias (números) sí se guardan.
- Al leer se vuelve a comprobar `es_maqueta`: si el edificio no lo es, 404.
- La foto vive en `formas/<medicion_id>.jpg`, junto a la base de datos (por defecto en
  `datos/`, fuera del repositorio).

**Aviso al dueño del contrato** (`docs/CONTRATO.md`, PU-002 y PU-035): esta excepción debe
quedar escrita junto a la regla «solo números» cuando se incorpore este documento. Se
avisó con `uak msg` al entregar PU-037.

Consecuencia que hay que conocer: si la Jetson mide y el centro de mando corre en la
laptop, la laptop recibe contornos y trayectorias pero **no** la foto; la pantalla dibuja
los contornos sin imagen de fondo. Para verlos sobre la foto, el servidor tiene que correr
en la misma máquina que mide. Cambiar eso es una decisión de privacidad del equipo, no de
este contrato.

## 6. Cómo lo cumple cada nodo

**La laptop (respaldo, sin dependencias nuevas).** `pulso.formas.formas_de_medicion(cuadros,
tiempos, zonas)` devuelve el cuerpo listo (falta `medicion_id`): contornos con GrabCut
sembrado con la zona que marcó el operador; si GrabCut no separa nada útil, umbral de
textura local; si tampoco, el rectángulo de la zona. `metodo` dice cuál se usó de verdad.
`pulso.formas.foto_jpeg(cuadro)` da el JPEG.

**Un nodo con otro modelo (la Jetson).** Lo único obligatorio es la forma de §3:

1. Tomar la foto de referencia (primer cuadro) y segmentar cada zona con su modelo.
2. Convertir cada máscara a contorno. `pulso.formas.contorno_de_mascara(mascara, zona_id,
   tipo, piso)` lo hace con OpenCV y marca `metodo: "modelo"`; o calcular polígono, área,
   centroide y caja por su cuenta.
3. Medir la frecuencia con el motor (`pulso.medir`), **no** con las máscaras (§1).
4. Calcular las trayectorias con `pulso.formas.trayectorias(seguimiento, tiempos, contornos)`
   a partir del seguimiento de puntos, o con su propio seguidor de puntos, submuestreadas.
5. `POST /api/mediciones` (como hoy) y, con el `id` que devuelve, `PUT /api/nodo/formas`
   con `modelo` = el nombre de su modelo y sin `referencia_jpg_base64` si el servidor está
   en otra máquina.

## 7. Lo que este contrato todavía no hace

- El nodo local (`app/services/nodo_local.py`) **no** llama todavía a `formas_de_medicion`
  al terminar una medición: `pulso.medir.medir` no expone el seguimiento ni el primer
  cuadro, y ninguno de los dos archivos es de esta tarea. Hasta ese cambio, las formas de
  una medición de la laptop solo existen si alguien las envía con `PUT /api/nodo/formas`.
- Las formas no se publican por `GET /api/stream`.
- No hay ruta para borrar formas; se reemplazan con otro `PUT`.
