# Spike: qué sirve para las formas y qué para la frecuencia (PU-037)

Pregunta: para guardar la forma y la posición de lo que mide la cámara (`docs/formas.md`),
¿basta OpenCV, o hace falta un modelo de segmentación de video o un seguidor de puntos
denso? ¿Y alguno de ellos sirve para medir la frecuencia?

Todo lo de este documento se corrió de verdad el 13 de diciembre de 2026 con
`scripts/probar_formas.py`. **Ningún número es estimado.** Lo que no corrió dice «no se
corrió» con su error. **Nada se midió en una Jetson**: la sección 5 se apoya solo en
documentación oficial, con enlaces.

## Conclusión

1. **Las formas (contornos) las hace OpenCV**, que ya es dependencia del proyecto: 177 ms
   para las 7 zonas de la foto de referencia y un parecido medio de 0.90 con el objeto
   verdadero. Es el respaldo de `pulso/formas.py` y es lo que debe usar la laptop.
2. **La frecuencia sale de puntos seguidos con precisión subpixel, nunca de una máscara.**
   Lucas-Kanade (lo que ya usa el motor): error de 0.0042 Hz. El borde de la máscara:
   error de 2.90 Hz (reporta la frecuencia de la cámara). La máscara de SAM 2.1: ninguna frecuencia
   (0 de 5 golpes sirvieron).
3. **SAM 2.1 no sirve en la laptop para el video**: 5.3 s por cuadro con 7 zonas; el
   video completo de 20 s no terminó en 20 minutos y llevó el proceso a 11 GB. Con la
   caja de la zona como única indicación, su contorno se pareció menos al objeto (0.59 de
   media) que el de GrabCut (0.90).
4. **CoTracker3 mide bien con 1.5 px (error de 0.0005 Hz) pero cuesta 32 veces más por
   cuadro que Lucas-Kanade** (181 ms contra 5.6 ms en la misma corrida), con 0.3 px de
   movimiento no dio frecuencia y Lucas-Kanade sí, y su licencia es no comercial.
5. **Para la Jetson:** OpenCV. Si el equipo quiere contornos de modelo, que sea sobre la
   foto de referencia (un cuadro), no sobre el video. Ver sección 5 para los requisitos.

## 1. Cómo se midió

**Máquina:** Mac con chip Apple M5, 10 núcleos, 16 GB de memoria, macOS 26.7.3
(Darwin 25.6.0), Python 3.12.15. Los modelos corrieron en la GPU integrada por MPS
(`torch 2.15.0`). La máquina estaba compartida con otros procesos del equipo durante las
corridas: los tiempos incluyen esa competencia y varían entre corridas (Lucas-Kanade dio
entre 2.0 y 5.6 ms por cuadro en corridas sobre el mismo tamaño de video). La tabla usa
los de la corrida principal.

**Video sintético** (`pulso.sintetico`, caso «sano»): 584 cuadros de 320 × 240 en 20 s,
3 pisos y 4 referencias (7 zonas), torre a 4.2 Hz con 1.5 px de amplitud tras cada golpe,
5 golpes, cámara moviéndose 4 px a 1.3 Hz con giro de 0.3°, ruido, cuadros perdidos y
cambio de brillo. La frecuencia verdadera es 4.2 Hz.

**Video real de la torre:** **no se corrió.** No existe ningún video en `datos/` (solo está
`pulso.sqlite3`). El script lo acepta cuando exista:
`python scripts/probar_formas.py --video datos/torre.mp4 --zonas datos/zonas.json --f-referencia-hz F`.

**Qué se mide por opción:**
- *Tiempo por cuadro:* tiempo de pared del seguimiento o la propagación, entre el número
  de cuadros. No incluye cargar el modelo ni leer el video (se dan aparte).
- *Memoria:* memoria residente máxima del proceso (`ru_maxrss`), cada opción en su propio
  proceso; y la memoria que MPS tenía asignada al terminar (`torch.mps.driver_allocated_memory`).
- *Error de frecuencia:* |f0 − 4.2 Hz|, con f0 calculada por el mismo `pulso.espectro.estimar_f0`
  en todas las opciones. Solo cambia de dónde salen las series de desplazamiento.
- *Parecido del contorno:* intersección sobre unión (0 a 1) entre el contorno y el
  rectángulo verdadero del objeto en el video sintético.

**Instalación** (entorno aparte, fuera del repositorio; nada de esto está en `pyproject.toml`):

```
uv venv --python 3.12 venv
uv pip install --python venv/bin/python torch torchvision numpy scipy opencv-python-headless psutil \
  "git+https://github.com/facebookresearch/sam2.git" \
  "git+https://github.com/facebookresearch/co-tracker.git"
curl -L -o pesos/sam2.1_hiera_tiny.pt https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt
curl -L -o pesos/scaled_online.pth https://huggingface.co/facebook/cotracker3/resolve/main/scaled_online.pth
venv/bin/python scripts/probar_formas.py --pesos pesos --salida resultado.json
```

| Paquete | Versión instalada | Pesos | Licencia | Cuenta o pago |
|---|---|---|---|---|
| OpenCV | `opencv-python-headless` 5.1.0 (ya en el proyecto) | ninguno | Apache 2.0 | no |
| SAM 2.1 | `sam2` del repositorio oficial, commit `2b90b9f` | `sam2.1_hiera_tiny.pt`, 156 MB | Apache 2.0 (código y pesos, según su README) | no |
| CoTracker3 | `cotracker` del repositorio oficial, commit `82e02e8` | `scaled_online.pth`, 102 MB | CC BY-NC 4.0 (no comercial) | no |

Las tres descargas se hicieron sin cuenta, sin llave y sin pagar.

**SAM 3 / SAM 3.1** (el modelo de segmentación de video más reciente en el repositorio
oficial de Meta, <https://github.com/facebookresearch/sam3>): **no se instaló ni se
corrió.** Su README pide «CUDA-compatible GPU with CUDA 12.6 or higher» y, para los pesos,
«please request access to the checkpoints on the SAM 3 Hugging Face repo. Once accepted,
you need to be authenticated to download the checkpoints». Eso exige una cuenta y una
solicitud de acceso, que esta tarea no permite, y esta máquina no tiene CUDA. Por eso se
probó SAM 2.1, el más reciente que se puede descargar sin cuenta.

## 2. Resultados

Video sintético «sano», 320 × 240, 7 zonas, Apple M5.

| Opción | Se instaló | Tiempo por cuadro | Memoria | Frecuencia | Error de frecuencia |
|---|---|---|---|---|---|
| **a. OpenCV, puntos** (Lucas-Kanade, 232 puntos; lo que usa el motor) | sí (ya estaba) | 5.6 ms, CPU | 176.5 MB máx. (3.7 MB sobre el video ya cargado) | 4.2042 Hz | **0.0042 Hz** |
| a. OpenCV, solo el borde de la máscara (umbral por cuadro) | sí | 3.9 ms, CPU | la misma corrida | 1.2990 Hz | **2.9010 Hz** |
| **b. SAM 2.1 hiera tiny**, video completo (584 cuadros) | sí | 5.6 s (MPS) en su última línea de avance; se interrumpió | 11 GB (lectura de `top`), intercambio a disco de 5.4 de 6.1 GB | no se corrió hasta el final | no se corrió hasta el final |
| b. SAM 2.1 hiera tiny, primeros 300 cuadros (10.3 s, 3 golpes) | sí | 5289.6 ms, MPS | 4514.2 MB máx. de proceso; 4018.2 MB asignados en MPS | ninguna (0 de 5 golpes sirvieron) | **sin frecuencia** (en esos mismos 300 cuadros los puntos de la opción a dan 4.2046 Hz, error 0.0046) |
| **c. CoTracker3 online**, los mismos 232 puntos | sí | 181.2 ms, MPS | 1425.9 MB máx. de proceso; 3365.7 MB asignados en MPS | 4.1995 Hz | **0.0005 Hz** |

Contornos sobre la foto de referencia (un solo cuadro, 7 zonas):

| Cómo | Tiempo para las 7 zonas | Parecido con el objeto (mín. / media / máx.) | Notas |
|---|---|---|---|
| a. GrabCut sembrado con la zona | 176.6 ms | 0.644 / 0.897 / 1.000 | El piso 2 quedó en 0.644: le recortó una esquina |
| a. Umbral de textura local | 4.0 ms | 0.856 / 0.882 / 0.900 | Más parejo, bordes menos ajustados |
| b. SAM 2.1 con la zona como caja | no se midió aparte (cada cuadro del video costó 5.3 s con las 7 zonas) | 0.399 / 0.589 / 0.719 | Devolvió casi la caja que se le dio: la zona marcada va 6 px por dentro del objeto y por sí sola ya se parece 0.61 a un piso |

### Detalle de cada corrida

**a. OpenCV.** Corrió completa. GrabCut funcionó en las 7 zonas (ninguna cayó al umbral ni
al rectángulo). A 1280 × 720 (mismo video sintético, generado a ese tamaño): GrabCut
2409.8 ms para las 7 zonas (parecido 0.969 a 0.999), Lucas-Kanade 16.7 ms por cuadro con
error de 0.0011 Hz, memoria máxima 636.9 MB; el borde de la máscara ahí no detectó ningún
golpe (frecuencia `null`).

**b. SAM 2.1, video completo.** **No terminó.** Se interrumpió a los 20 min 14 s de
proceso; su última línea de avance fue
`propagate in video: 38%| 220/584 [19:23<33:56, 5.59s/it]`. En ese momento `top` daba 11 GB
para el proceso y el sistema tenía 5.4 de 6.1 GB de intercambio en uso. El predictor de
video de SAM 2 carga todos los cuadros reescalados a 1024 × 1024 antes de empezar y
guarda memoria por cada cuadro y cada objeto.

**b. SAM 2.1, 300 cuadros.** Corrió completa en MPS al primer intento: 26 min 38 s en total
(1597.5 s) para 10.3 s de video; 0.38 s para cargar el modelo, 8.5 s para leer los cuadros
y 5289.6 ms por cuadro al propagar las 7 zonas. Dio máscara en los 300 cuadros para las 7
zonas. La serie de posiciones de esas máscaras, pasada por el mismo cálculo, no dio
frecuencia: «0 de 5 golpes sirvieron (se necesitan 3): menos de 3 ciclos útiles por
golpe». Se le dio como indicación la caja de cada zona (lo que marca el operador), sin
puntos adicionales; con otra indicación el contorno podría ajustarse mejor, y eso no se probó.

**c. CoTracker3.** Corrió completa en MPS al primer intento, en 107 s en total, con
ventana de 16 cuadros. Se le dieron los mismos 232 puntos de partida que elige el motor y
sus trayectorias pasaron por la misma compensación de cámara y el mismo espectro.
Con la torre moviéndose solo 0.3 px (cámara igual, 4 px a 1.3 Hz), CoTracker3 **no dio
frecuencia**: «2 de 5 golpes sirvieron (se necesitan 3): el pico no se distingue del
ruido», a 165.9 ms por cuadro. En esa misma corrida Lucas-Kanade dio 4.2119 Hz (error
0.0119) a 2.0 ms por cuadro.

### La frecuencia no sale del borde

| Caso (video sintético) | Puntos (Lucas-Kanade) | Solo el borde de la máscara |
|---|---|---|
| Torre 1.5 px, cámara 4 px a 1.3 Hz | 4.2042 Hz (error 0.0042) | 1.2990 Hz (error 2.9010): la frecuencia de la cámara |
| Torre 1.5 px, cámara quieta | 4.2002 Hz (error 0.0002) | 4.2047 Hz (error 0.0047) |
| Torre 0.3 px, cámara quieta | 4.1995 Hz (error 0.0005) | ninguna: 0 de 9 golpes sirvieron |
| Torre 0.3 px, cámara 4 px a 1.3 Hz | 4.2119 Hz (error 0.0119) | ninguna: 0 de 2 golpes sirvieron |

El borde solo acierta en el caso que la demo no garantiza: movimiento de más de un pixel y
cámara perfectamente quieta. Con una posición por zona solo se puede restar la traslación
de la cámara, no su giro, y por debajo de un pixel el borde casi no cambia. El primer
renglón y el tercero están fijados como prueba en `pulso/tests/test_formas.py`
(`test_la_frecuencia_sale_de_puntos_no_del_borde` y la que le sigue).

## 3. Qué significa para el producto

- `pulso/formas.py` implementa la opción a y es el respaldo: no añade dependencias y da
  contornos en menos de 0.2 s a 320 × 240 y 2.4 s a 1280 × 720, una vez por medición.
  A 1280 × 720 conviene `metodo="umbral"` (26.7 ms) si esos 2.4 s estorban.
- El motor de medición no cambia. SAM 2.1 no dio frecuencia. CoTracker3 dio 0.0005 Hz de
  error contra 0.0042 Hz de Lucas-Kanade con 1.5 px, los dos por debajo del piso de
  incertidumbre de 0.02 Hz que reporta el motor, y falló con 0.3 px.
- El contrato admite contornos de otro modelo (`metodo: "modelo"`, `modelo: "<nombre>"`);
  `pulso.formas.contorno_de_mascara` convierte una máscara al formato.

## 4. Recomendación

**Laptop (la demo):** opción a, tal como queda en `pulso/formas.py`. No instalar SAM ni
CoTracker.

**Jetson:** opción a también. Es el mismo código y solo necesita OpenCV y NumPy. Si el
equipo de la Jetson quiere contornos más finos, que corra un segmentador **una vez, sobre
la foto de referencia**, y envíe el resultado con `metodo: "modelo"`; la frecuencia y las
trayectorias siguen saliendo del seguimiento de puntos. No se recomienda el predictor de
video de SAM 2 ni CoTracker para el video: en esta laptop ya son 5.3 s y 181 ms por
cuadro, contra los 33 ms que dura un cuadro a 30 por segundo, y no mejoran la frecuencia.
Cuánto tardarían en la Jetson no se midió.

## 5. Viabilidad en una Jetson (documentación oficial; **no se midió en una Jetson**)

`.uak/PROJECT.md` dice que el equipo tiene una «Jetson Nano». No se sabe aquí si es la
Jetson Nano original o una Jetson Orin Nano, y la respuesta cambia:

| Opción | Jetson Nano original (JetPack 4.6.x) | Jetson Orin Nano (JetPack 6 o 7) |
|---|---|---|
| a. OpenCV | **Viable según la documentación:** JetPack incluye OpenCV (4.1.1 en JetPack 4.6.1). Riesgo: ese JetPack es Ubuntu 18.04 y el proyecto pide Python ≥ 3.12 (`pyproject.toml`); hay que resolver Python y OpenCV para esa versión. No medido | **Viable según la documentación:** JetPack incluye OpenCV. No medido |
| b. SAM 2.1 | **No viable según sus requisitos:** SAM 2 pide `python>=3.10` y `torch>=2.5.1`; la última versión de PyTorch que NVIDIA publica para JetPack 4.x es la 1.11 (JetPack 4.6.1) | **Posible según los requisitos:** NVIDIA publica PyTorch 2.6 para JetPack 6.1 y versiones más nuevas para JetPack 6.2 y 7, y mantiene un paquete oficial de Isaac ROS para SAM 2 (con `sam2.1_hiera_tiny`, por Triton y ONNX). Esa página no publica cuadros por segundo. No medido |
| c. CoTracker3 | **No viable por la misma razón** (PyTorch reciente). Además su README dice: «We strongly recommend installing both PyTorch and TorchVision with CUDA support, although for small tasks CoTracker can be run on CPU» | **Posible según los requisitos** (PyTorch con CUDA). Licencia no comercial. No medido |
| SAM 3 | No viable (pide CUDA 12.6 o superior y PyTorch 2.7) | No se evaluó: sus pesos piden solicitud de acceso |

Fuentes:

- JetPack 4.6.6 (el que corresponde a la Jetson Nano original; Ubuntu 18.04, CUDA 10.2 y
  OpenCV 4.1.1 según la sección de JetPack 4.6.1 de la misma página):
  <https://developer.nvidia.com/jetpack-sdk-466>
- Fin de vida de JetPack 4 («JetPack 4.6.6 marks the final release for JetPack 4 series»;
  Jetson Nano queda en 4.6.x; para desarrollo nuevo recomiendan JetPack 6 con Jetson Orin):
  <https://forums.developer.nvidia.com/t/announcing-end-of-life-for-nvidia-jetpack-4-with-the-release-of-jetpack-4-6-6/314301>
- Matriz de compatibilidad de PyTorch para Jetson (1.11 con JetPack 4.6.1; 2.5 y 2.6 con JetPack
  6.1; 2.7 y 2.8 con JetPack 6.2; hasta 2.15 con JetPack 7.1):
  <https://docs.nvidia.com/deeplearning/frameworks/install-pytorch-jetson-platform-release-notes/pytorch-jetson-rel.html>
- Instalación de PyTorch en Jetson:
  <https://docs.nvidia.com/deeplearning/frameworks/install-pytorch-jetson-platform/index.html>
- JetPack actual («JetPack includes optimized computer vision libraries like OpenCV»;
  JetPack 7 sobre Ubuntu 24.04 para Jetson Orin y Thor):
  <https://developer.nvidia.com/embedded/jetpack>
- Paquete oficial de NVIDIA Isaac ROS para SAM 2:
  <https://nvidia-isaac-ros.github.io/repositories_and_packages/isaac_ros_image_segmentation/isaac_ros_segment_anything2/index.html>
- Requisitos de SAM 2 (README oficial): <https://github.com/facebookresearch/sam2>
- Requisitos y licencia de CoTracker (README y `LICENSE.md` oficiales):
  <https://github.com/facebookresearch/co-tracker>
- Requisitos de SAM 3 (README oficial): <https://github.com/facebookresearch/sam3>

Lo que estas fuentes **no** dicen y por tanto aquí no se afirma: cuántos cuadros por
segundo da cada modelo en una Jetson concreta, ni cuánta memoria usa ahí. Eso solo se sabe
midiéndolo en la placa.

## 6. Límites de este spike

- Un solo tipo de video, sintético y de 320 × 240 (más una corrida de la opción a en
  1280 × 720). Los objetos son rectángulos con textura sobre fondo liso: un caso fácil
  para segmentar. Una maqueta real con fondo desordenado puede dar contornos peores con
  GrabCut; por eso el respaldo cae a umbral y a rectángulo, y dice cuál usó.
- No hay video real de la torre: ninguna cifra de aquí es de la maqueta.
- Solo se probó el modelo más chico de SAM 2.1 (hiera tiny) y el modelo online de CoTracker3.
- No se probó `torch.compile`, cuantización, TensorRT ni ONNX.
- Los tiempos son de una máquina compartida con otros procesos.
- Nada se midió en una Jetson.
