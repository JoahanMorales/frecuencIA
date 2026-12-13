# Nodo de campo en la Jetson

La Jetson graba la ventana de medición con la hora real de cada cuadro y mide con el motor
`pulso/`, sin cambiarlo. De la Jetson salen números; el video y la foto de referencia se quedan
en `jetson/capturas/` (ignorada por git).

## Instalar

```bash
git clone https://github.com/JoahanMorales/frecuencIA && cd frecuencIA
uv sync                      # motor y pruebas, con Python 3.12 (uv lo descarga)
python3 -c "import cv2; print(cv2.getBuildInformation())" | grep GStreamer   # debe decir YES
```

Hay dos Python a propósito:

| Para | Se usa | Por qué |
|---|---|---|
| Grabar (`jetson/grabar.py`) | `python3` del sistema, con el OpenCV de JetPack | Es el que trae GStreamer; la cámara de cable plano solo se abre con `nvarguscamerasrc`. |
| Medir (`pulso/`) | `uv run python` | El proyecto pide Python 3.12 y sus versiones de NumPy, SciPy y OpenCV. |

## Grabar y medir

```bash
# 1. Con la escena quieta. Toma la foto de referencia y graba 20 s: cinco golpecitos a la torre.
python3 jetson/grabar.py --csi            # cámara de cable plano; --usb 0 para una cámara USB
# 2. Zonas (un rectángulo por piso y tres o más referencias fijas) sobre la foto de referencia,
#    guardadas como jetson/capturas/torre.zonas.json con la forma del contrato.
# 3. Medir y enviar al servidor (solo números).
uv run python -m pulso.nodo --edificio ID --archivo jetson/capturas/torre.mp4 --api http://LAPTOP:8000
```

El grabador rechaza la grabación, con el número medido, si la cámara entrega menos de 25 cuadros
por segundo reales o deja un hueco de más de 100 ms; en ese caso no queda video que medir.

Pruebas: `uv run pytest -q jetson/tests/`.

## Informe de la primera corrida (13 dic 2026)

| Dato | Valor |
|---|---|
| Jetson | NVIDIA Jetson Orin Nano Developer Kit Super, JetPack 6.2.3 (L4T R36, kernel 5.15.199-tegra) |
| Cámara | IMX219 de cable plano (Raspberry Pi Camera v2), por `nvarguscamerasrc`, `sensor-id=0` |
| Resolución y modo | 1280x720 a 60 cuadros por segundo nominales, en gris |
| Cuadros por segundo reales | 59.98 (301 cuadros en 5.001 s) |
| Jitter | 0.60 ms (desviación estándar del intervalo entre cuadros) |
| Hueco mayor entre cuadros | 19.4 ms (el máximo permitido es 100 ms) |
| Distancia a la torre, iluminación, golpes, frecuencia | **no medidos**: ver abajo |
| Pruebas del motor en la Jetson | `uv run pytest -q pulso/tests` pasa completo en 75 s |
| Pruebas del grabador | `uv run pytest -q jetson/tests/` pasa (6 pruebas, con una cámara falsa) |

Los números de la cámara salen de `python3 jetson/grabar.py --csi --duracion 5`: una grabación de
prueba de 5 s, no la ventana de 20 s. La exposición quedó en automático.

### Medición real de la torre: no se corrió

La cámara ya entrega imagen, pero en la grabación de prueba apuntaba al techo (una lámpara y una
caja), no a la torre. No hubo golpes ni zonas que medir. Falta: cámara en tripié de frente a la
torre, zonas marcadas sobre la foto de referencia, y la grabación de 20 s con los cinco golpecitos.
Golpes detectados, frecuencia e incertidumbre de la torre real: **no medidos**.

Para llegar hasta aquí hubo que corregir el arranque: la Jetson arranca desde la tarjeta SD y la
configuración de cámara que cuenta es la del `extlinux.conf` de la SD (overlay «IMX219 Dual»).
Con el overlay de un solo conector el sensor no contestaba (`imx219 9-0010: error during i2c read
probe (-121)`) y no existía `/dev/video0`.

### Medición con video sintético (`origen: sintetico`, `demo_data: true`)

No es una torre real. Sirve solo para saber que el motor corre en la Jetson y cuánto tarda.

| Caso | Resultado | Tiempo de `medir()` |
|---|---|---|
| sano | aceptada · 4.198 ± 0.020 Hz · calidad 0.96 · 5 golpes · 29.2 cuadros por segundo | 2.7 s |
| rojo | aceptada · 3.400 ± 0.020 Hz · calidad 0.96 · 5 golpes · 29.2 cuadros por segundo | 2.7 s |

### Lo que falla o falta en la Jetson, para el motor

1. `pulso/captura.py` abre la cámara por número (`--camara N`) con V4L2. Una cámara de cable plano
   en la Jetson no se abre así: entrega Bayer crudo y necesita la tubería `nvarguscamerasrc` de
   GStreamer. Además el OpenCV que instala `uv` no trae GStreamer. Por eso el grabador va aparte y
   la medición entra por `--archivo`. Con una cámara USB, `--camara N` debería funcionar: no se probó.
2. La tubería de la cámara de cable plano (`tuberia_csi` en `grabar.py`) funciona a 1280x720 y 60
   cuadros por segundo. La exposición fija (`aelock`, `exposuretimerange`) no se ha probado: hoy
   va en automático, y el brillo puede cambiar entre cuadros.
3. La Jetson no tiene IMU. El movimiento de la cámara se decide solo con las zonas de referencia.
4. Las zonas se marcan a mano. Las formas por segmentación dependen de PU-037.
