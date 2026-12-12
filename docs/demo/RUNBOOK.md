# Guía de operación de la demo

Pulso Urbano es **tamizaje para priorizar inspecciones**: no certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. La pantalla lo dice siempre; quien presenta también.

El color que salga es el medido y no se fuerza: el guion dice «cambia de color», no «se pone en rojo».

## 1. Antes del día

- [ ] `uv sync` y `npm --prefix web ci` en la laptop de la demo (una sola vez, con internet).
- [ ] `uv run python scripts/demo.py --comprobar` sale con «Todo listo.» usando la cámara de la demo.
- [ ] Hay un **video grabado de una medición real** de la torre (plan B) con sus zonas al lado, como `torre.zonas.json` junto a `torre.mp4`. `uv run python scripts/demo.py --comprobar --archivo torre.mp4` sale con «Todo listo.».
- [ ] Hay un video de la demo completa grabado por una persona del equipo (último respaldo).

## 2. Montaje (llegar 30 min antes)

- [ ] **Cámara en tripié**, quieta, a la altura de la mitad de la torre y de frente. Nada de sostenerla con la mano.
- [ ] **Fondo liso** detrás de la torre (cartulina o pared), sin gente pasando.
- [ ] **Luz de frente** a la torre (lámpara o ventana detrás de la cámara), nunca a contraluz. Sin sombras que se muevan.
- [ ] **Marcas por piso**: una marca con textura (cinta con rayas o un punto negro) en cada piso, visible desde la cámara.
- [ ] **Tres o más puntos de referencia** a los lados de la torre y **fuera de la plataforma que se mueve** (sobre la mesa o la pared): sirven para quitar el movimiento de la cámara.
- [ ] **Exposición fija** en la cámara (sin autoexposición ni autoenfoque) para que el brillo no cambie entre cuadros.
- [ ] `uv run python scripts/demo.py --reiniciar` arranca la app con la base limpia y abre el navegador en el centro de mando (`#/mapa`).
- [ ] En «Tomar pulso», marcar las zonas sobre el cuadro de la cámara: un rectángulo por piso y tres o más de referencia. El nodo debe decir que la cámara, la luz y los cuadros por segundo alcanzan.
- [ ] **Línea base tomada el mismo día** y con el mismo secado del pegamento que la medición después del «sismo» (el pegamento blanco sigue endureciendo un día entero y eso sube la frecuencia). Si se puede, se toma aquí, antes de subir.

## 3. Los seis pasos de la demo

| # | Qué se pulsa | Qué se ve | Si algo falla |
|---|---|---|---|
| 1 | Abrir **Centro de mando** | El mapa de la CDMX con los edificios por color y la lista «Revisar en este orden». Un edificio sin línea base está en gris «Sin línea base», no en verde. | Si no carga el mapa de calles, se dibuja el contorno local: seguir igual. Si la página no abre, recargar `http://127.0.0.1:8000/#/mapa`; si el servidor cayó, Ctrl+C y `uv run python scripts/demo.py`. |
| 2 | **Tomar pulso** → elegir la torre → **Medir** y dar cinco golpecitos, dejándola oscilar sola entre uno y otro | La vibración de cada piso en vivo, el espectro y el resultado con su incertidumbre. Al terminar, **Guardar como línea base**: la torre pasa a verde. | Si dice «Medición rechazada», leer el motivo en pantalla (luz, cuadros por segundo, golpes) y repetir una vez. Si se rechaza dos veces, pasar al plan B. |
| 3 | **Registrar sismo** → sacudir y dañar la torre → **Tomar pulso** otra vez | Todos pasan a gris «Pendiente de medir tras el sismo». Después, la frecuencia cae en la gráfica antes/después y el edificio **cambia de color** en el mapa sin recargar; la lista se reordena. | Si la torre colapsa o la medición falla, pasar al plan B: la ficha dice «medición grabada el …». No se inventa un color. |
| 4 | **Informe** | El orden de inspección con el porqué de cada edificio, las cifras con su origen y el aviso de tamizaje, listo para imprimir. | Sin llave de Anthropic o sin internet el texto sale de la plantilla fija, rotulada: es correcto, seguir. |
| 5 | Otra persona mueve suavemente el tripié mientras se dan los golpecitos; **Tomar pulso** | Dos curvas: la cruda sin pico claro o con un pico ajeno; la compensada conserva el pico del edificio. | Si se rechaza por movimiento de cámara, decir por qué (las referencias se movieron con la torre o hubo sombras) y mostrar la medición anterior. |
| 6 | Abrir la **ficha** del edificio → validación | Cámara contra acelerómetro, con la diferencia en Hz y en %. | Si no hay referencia cargada, decirlo y no mostrar cifras. |

## 4. Plan B en menos de 30 s

1. En la terminal de la app: **Ctrl+C**.
2. `uv run python scripts/demo.py --archivo torre.mp4` (las zonas se toman de `torre.zonas.json`, junto al video).
3. El navegador se abre solo en `#/mapa`. «Tomar pulso» mide ahora el video grabado con la misma tubería, y la Medicion queda con `origen: archivo`: la ficha dice «medición grabada el …». No es una animación: es una medición real de antes.

Si tampoco funciona: poner el video de la demo completa y narrarlo.

## 5. Qué decir de los números

- Las cifras salen de la medición en vivo o de la grabada, y la pantalla dice cuál es cuál.
- Las mediciones con el video sintético de las pruebas van rotuladas como demostración (`demo_data`) y nunca se presentan como de un edificio real.
- Los umbrales del semáforo son de demostración, sin calibrar: se dice en voz alta.
