# Respuestas a objeciones · Pulso Urbano

Para la ronda de preguntas. Cada respuesta cabe en unos 20 segundos. Primero va lo que se dice; debajo, lo que hay detrás, por si repreguntan.

Tres reglas:
- Si no lo sabemos, se dice «no lo sabemos» o «no lo hemos medido».
- Ninguna cifra fuera de «Se puede decir en el pitch» de `docs/HECHOS.md`.
- Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.

## 1. ¿Y si la cámara tiembla?

**Se dice:** «Hacemos tres cosas. Medimos antes y después del sismo, no durante. Seguimos puntos que no deberían moverse; si se mueven en la imagen, es la cámara, y ese movimiento se resta. Y comparamos cada piso con el de abajo, así lo que mueve a todos por igual se cancela. Lo acaban de ver cuando movimos el tripié.»

**Detrás:**
- En el prototipo están hechas las dos últimas: puntos de referencia y movimiento relativo entre pisos.
- Las pruebas del proyecto usan video sintético en el que la cámara se mueve más que la estructura. Es una prueba con datos generados, no con un edificio.
- Que la cámara se mueva no rechaza la medición. Si los puntos de referencia no ajustan bien, la calidad baja y el sistema lo dice.
- Lo que no está hecho: un sensor de movimiento en la propia cámara. Es una idea para después.
- Lo que no sabemos: cuánto se mueve una cámara montada en un poste de la ciudad y si la corrección alcanza. Eso lo mediría el piloto.

## 2. ¿Funciona en un edificio real y no solo en una maqueta?

**Se dice:** «No está demostrado aquí. La maqueta la movemos a mano. Un edificio real se mediría con la vibración que le dan el viento y el tráfico, que es mucho más pequeña. Eso es lo que el piloto tiene que validar.»

**Detrás:**
- Medir vibración con video está publicado, pero en laboratorio: en el MIT, en una viga y un tubo, comparado contra vibrómetro láser y acelerómetro (F9); y en mesa vibratoria, con muros de mampostería, donde la frecuencia bajó conforme se acumulaba el daño (F10).
- Ninguna de esas referencias mide un edificio en la ciudad con cámaras de videovigilancia. Nuestro programa tampoco es el del MIT: es la misma idea con otro método.
- La frecuencia también cambia con la masa y la temperatura, y un daño importante puede moverla poco en estructuras grandes (F12).

## 3. ¿Qué pasa de noche o con lluvia?

**Se dice:** «No lo hemos probado. El prototipo pide buena luz. Lo que sí hace es no inventar: si la imagen no alcanza, rechaza la medición y dice por qué. Ese edificio se queda en gris, no en verde.»

**Detrás:**
- Una medición se rechaza, con el motivo en pantalla, si se pierden demasiados puntos, si la cámara da pocos cuadros por segundo o si el pulso no se distingue con claridad.
- Una medición rechazada no cambia el color de un edificio.
- En el piloto se contaría qué parte de las mediciones se pierde de noche, con lluvia o con la vista tapada.

## 4. ¿Y la compresión de las cámaras del C5?

**Se dice:** «No lo hemos medido. La compresión puede quitarle precisión a la medición, y no sabemos cuánta. Es de lo primero que mediría el piloto.»

**Detrás:**
- El C5 reportó 119,653 cámaras de videovigilancia en junio de 2026 (F6). Ese boletín no dice su resolución, sus cuadros por segundo ni su compresión.
- No afirmamos que esas cámaras sirvan para medir edificios, ni cuántos edificios cubrirían.
- El prototipo está hecho para una cámara web o un archivo de video. Rechaza la medición si llegan menos de 25 cuadros por segundo reales.

## 5. ¿Puede dar una falsa tranquilidad?

**Se dice:** «Sí, es el riesgo más serio, y por eso el verde no dice "seguro". Dice "Sin cambio medible". Un edificio que no se ha medido está en gris. Y esto ordena la fila de inspecciones: no saca a ningún edificio de la fila.»

**Detrás:**
- En estructuras grandes, un daño importante puede cambiar poco la frecuencia y pasar inadvertido (F12). Un verde no descarta daño.
- Después de un sismo, todos los edificios pasan a gris hasta que se vuelven a medir. Ninguno conserva su verde de antes.
- Si la medición es imprecisa, el edificio queda en gris, «Medición no concluyente».
- El aviso de tamizaje aparece en el mapa, en cada informe y en esta presentación.

## 6. ¿Y la privacidad?

**Se dice:** «El equipo que mide procesa el video ahí mismo y solo envía números: cuánto se movió cada piso y el resultado. No guarda ni sube video.»

**Detrás:**
- En el prototipo, la única imagen que se muestra es un cuadro para marcar las zonas, y solo se entrega a la misma máquina.
- En un piloto con cámaras del C5, el acceso sería controlado y limitado a las cámaras que ven los edificios elegidos. Las reglas de ese acceso las pone el gobierno, no nosotros.

## 7. ¿Por qué 5 % y 15 %?

**Se dice:** «Son umbrales de demostración. No están calibrados y no salen de ningún estudio. Los pusimos para mostrar cómo funciona el semáforo. Calibrarlos con edificios reales es trabajo del piloto.»

**Detrás:**
- La pantalla y el informe los rotulan así: umbrales de demostración, sin calibrar.
- El semáforo descuenta el margen de error de la medición. Un cambio menor que ese margen no cuenta como cambio.
- La regla es fija y se puede leer. El color no lo decide un modelo de lenguaje.

## 8. ¿Quién responde si se equivoca?

**Se dice:** «El sistema no decide sobre ningún edificio. Propone un orden de visita. La decisión sobre un edificio sigue siendo del ingeniero que lo inspecciona y de la autoridad. Quién responde por el uso de la lista no está definido hoy: tiene que quedar por escrito antes de empezar un piloto.»

**Detrás:**
- Puede equivocarse en los dos sentidos: marcar un edificio que no tiene daño, o no marcar uno que sí lo tiene. Por eso no sustituye la inspección.
- Cada resultado guarda con qué mediciones se calculó y con qué margen de error, para que un especialista pueda revisarlo.

## 9. ¿Cuánto cuesta?

**Se dice:** «No lo hemos estimado. El prototipo corre en una laptop con una cámara web, sin instalar nada en el edificio. El costo de un piloto depende de cuántos edificios, de qué cámaras y de los instrumentos para comparar. No vamos a dar un número que no tenemos.»

## Otras que pueden salir

**¿Esto ya se usa en alguna ciudad?** «No encontramos que se use así. No hicimos una búsqueda exhaustiva, así que no decimos que somos los primeros.»

**¿Lo validó el MIT o la UNAM?** «No. Citamos trabajos publicados que muestran que el principio funciona en laboratorio. Nadie externo ha validado este prototipo.»

**¿La inteligencia artificial decide el color?** «No. El color sale de una cuenta fija con la medición y su margen de error. El modelo de lenguaje solo redacta el informe, y las cifras las pone el programa. Si no hay conexión, el informe sale de una plantilla con las mismas cifras, y la pantalla lo dice.»

**¿Y si un edificio no tiene medición previa?** «Entonces no hay con qué comparar, y queda en gris, "Sin línea base". Por eso hay que tomarle el pulso antes del sismo, y eso es parte del piloto.»

**¿Cuántos edificios tienen sensores hoy?** «No tenemos ese dato con fuente, así que no lo decimos.»

**¿Cuánto tardó la revisión de 2017?** «No tenemos una fuente que lo diga. Lo que sí está documentado son 11,780 cédulas de inspección rápida y los problemas que reportó el propio Instituto para la Seguridad de las Construcciones (F4).»

## Fuentes citadas

Las claves F4, F6, F9, F10 y F12 remiten a la tabla «Fuentes abiertas» de `docs/HECHOS.md`, con sus URL y su fecha de consulta.
