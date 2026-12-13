"""Umbrales del motor de medición. Único lugar donde viven (IDEA.md §5, pasos 4 a 6)."""

# Un pulso son varios golpecitos; la frecuencia es la mediana entre golpes.
GOLPES_POR_PULSO = 5
GOLPES_MINIMOS = 3
# Ciclos de oscilación libre que debe tener el tramo analizado de cada golpe. Con el tramo
# del 90 % al 10 % (0.35/ζ ciclos) se aceptan torres de hasta ζ ≈ 0.11 (PU-029).
CICLOS_MINIMOS = 3.0
# Umbral de aceptación de `calidad` (0 a 1).
CALIDAD_MINIMA = 0.5
# La incertidumbre (1 sigma entre golpes) nunca se reporta por debajo de este piso.
PISO_INCERTIDUMBRE_HZ = 0.02
# Por debajo de esto un modo superior se pliega dentro de la banda.
FPS_MINIMO = 25.0
HUECO_MAXIMO_S = 0.1

# Banda de búsqueda de la línea base; nunca pasa de la mitad de los cuadros por segundo reales.
BANDA_HZ = (0.5, 12.0)
# Con línea base, la búsqueda se limita a este rango alrededor de ella para no saltar de modo.
RANGO_BASE = (0.5, 1.15)

# Detección de golpes: un golpe es un pico de la envolvente que sube al menos esta
# fracción del pico mayor, separado del anterior por al menos SEPARACION_GOLPES_S.
UMBRAL_GOLPE = 0.25
SEPARACION_GOLPES_S = 0.5
# Se analiza desde ESPERA_TRAS_GOLPE_S después del golpe y siempre el mismo tramo de la
# caída (de TRAMO_ALTO a TRAMO_BAJO del pico): en uniones flojas la frecuencia depende
# de la amplitud.
ESPERA_TRAS_GOLPE_S = 0.1
# Del 90 % al 10 % (PU-029; antes 80 % a 20 %, que rechazaba toda torre con ζ > 5.5 %).
TRAMO_ALTO = 0.9
TRAMO_BAJO = 0.1
# Ciclos útiles que se piden cuando el tramo se corta en el golpe siguiente sin llegar a
# TRAMO_BAJO: una oscilación estable de la cámara da tramos así. Con 3 ciclos se colaba una
# senoide de 1.3 Hz de 200; las torres poco amortiguadas tienen de sobra (PU-029).
CICLOS_SIN_CAIDA = 4.0
# Un golpe cuenta solo si la recta ajustada al logaritmo de su envolvente baja de esta
# fracción del pico antes del golpe siguiente. Con el tramo 80-20 esto venía implícito; al
# medir desde el 90 % se pide aparte: una oscilación estable de la cámara casi no decae.
CAIDA_MINIMA_GOLPE = 0.8
# Los golpes de una misma torre concuerdan: si la desviación estándar entre golpes supera
# esta fracción de la mediana, la medición no es suficiente (ruido que pasó como golpes).
# Golpes sintéticos de 2 a 6.5 Hz con ζ ≤ 8 % se dispersan ≤ 2 %; el ruido, 9 % o más.
DISPERSION_MAXIMA = 0.05

# Prominencia del pico: potencia del pico sobre la mediana del espectro en la banda, en dB.
# Por debajo de la mínima el golpe no cuenta; la de referencia corresponde a calidad 1.
PROMINENCIA_MINIMA_DB = 12.0
PROMINENCIA_REFERENCIA_DB = 30.0
# Factor sobre la calidad cuando el pico dominante global cae fuera del rango de la línea base.
FACTOR_PICO_FUERA_DE_RANGO = 0.85

# ---------------------------------------------------------------- veredicto de la cámara
# Medidos sobre el video sintético (PU-035; la tabla está en docs/CONTRATO.md, «Veredicto
# de la cámara»). Son umbrales de demostración: falta calibrarlos con video real.
#
# Cámara quieta: con la cámara fija, las referencias «se mueven» solo por el ruido del
# seguimiento. En 31 videos de cámara fija (10 de ellos con el doble de ruido de sensor) el
# RMS horizontal de las referencias fue de 0.0012 a 0.0053 px y el pico de rotación de
# 0.0020 a 0.0089 grados; los umbrales quedan unas 4 veces por encima del máximo medido.
# Por debajo de los dos no se corrige nada.
CAMARA_QUIETA_PX = 0.02
CAMARA_QUIETA_GRADOS = 0.03
# Residuo mediano del ajuste de las referencias (pixeles) por encima del cual no se confía
# en la compensación. Con el video sintético queda entre 0.02 y 0.05 px, se mueva o no la
# cámara; 0.5 px es diez veces eso. Sin calibrar con video real (venía de PU-011).
RESIDUO_MAXIMO_PX = 0.5
# La cámara y la torre no se pueden separar cuando la cámara se mueve con amplitud
# comparable dentro de la banda de la torre. La banda es la frecuencia de la torre más o
# menos la resolución del tramo analizado (frecuencia / ciclos útiles por golpe: dos picos
# más juntos que eso salen como uno solo), y nunca menos de SEPARACION_MINIMA_CAMARA_HZ.
SEPARACION_MINIMA_CAMARA_HZ = 0.3
# «Comparable»: el movimiento que la cámara le mete al último piso, dentro de esa banda, es
# al menos esta fracción del movimiento de la torre que queda tras compensar. Medido: con la
# cámara lejos de la torre en frecuencia (1.3 Hz, aleatoria, o a 0.6 Hz o más) la razón fue
# de 0.001 a 0.03; con la cámara a 0.3 Hz o menos, de 1.0 a 13. El umbral queda en el hueco.
# Las dos amplitudes son RMS de toda la ventana, y la torre solo suena un rato tras cada
# golpe: 0.3 equivale a una cámara de unos 0.12 px contra golpes de 1.5 px, que es lo que
# mide la torre al final del tramo analizado (TRAMO_BAJO).
RAZON_CAMARA_COMPARABLE = 0.3
