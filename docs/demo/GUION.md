# Guion de la demo · Pulso Urbano

Para quien presenta el domingo 13 de diciembre de 2026. Hay dos versiones: 5 minutos y 3 minutos. Las dos siguen los pasos de `IDEA.md` §4. La operación de la laptop (qué se pulsa, cómo pasar al plan B) está en `docs/demo/RUNBOOK.md`.

Los tiempos son los planeados. No están ensayados: se ajustan en el ensayo con cronómetro.

## Reglas de voz

1. Frases cortas. Sin tecnicismos. «Frecuencia» se explica una vez con la cuerda de guitarra y después se dice «su nota» o «su pulso».
2. Se dice **«cambia de color»**. Nunca se anuncia qué color va a salir. El color es el que se mide.
3. Se dice **«tamizaje para priorizar inspecciones»**. Nunca «seguro», «certifica», «detecta daño» ni «diagnóstico».
4. Verde se lee como en pantalla: «Sin cambio medible». No se dice «está bien».
5. Solo se dicen las cifras de la lista de abajo. Las cifras que salgan en pantalla durante la medición se leen tal cual, con su margen de error.
6. No se dice «nadie lo hace», «es el primero», «validado por el MIT» ni cuánto tardó la revisión de 2017. Ver `docs/HECHOS.md`, «No decir».

## Cifras que se pueden decir

Todas vienen de «Se puede decir en el pitch» de `docs/HECHOS.md`. Entre paréntesis, su fuente en ese documento.

| Frase | Fuente |
|---|---|
| El 19 de septiembre de 2017, un sismo de magnitud 7.1 ocurrió a unos 120 km de la ciudad | F1, F2 |
| Se estima que colapsaron alrededor de 50 edificaciones (decir «se estima»; es de Rodríguez, 2019) | F2 |
| La mayoría de los colapsos fueron en edificaciones de menos de 10 niveles | F2 |
| Se generaron 11,780 cédulas de inspección rápida (son cédulas, no edificios) | F4 |
| El Instituto para la Seguridad de las Construcciones reportó falta de coordinación, revisiones duplicadas y brigadas sin técnicos especializados | F4 |
| El C5 reportó 119,653 cámaras de videovigilancia en junio de 2026 (solo como infraestructura que existe) | F6 |
| Medir la vibración de una estructura con video está publicado: en el MIT se comparó contra vibrómetro láser y acelerómetro, en una viga y un tubo | F9 |
| En ensayos de laboratorio con muros de mampostería en mesa vibratoria, la frecuencia medida por video bajó conforme se acumulaba el daño | F10 |
| Los cambios en la frecuencia natural son uno de los indicadores de daño más estudiados en monitoreo estructural | F12 |
| La frecuencia también cambia con la masa y la temperatura, y un daño importante puede mover poco la frecuencia en estructuras grandes | F12 |

## Antes de subir (paso 0, no se muestra)

| Se hace | Se ve en pantalla |
|---|---|
| Cámara en el tripié, apuntando a la torre. Se marcan las zonas sobre la imagen: una por piso y tres o más de referencia, sobre la mesa y fuera de la plataforma que se mueve | El cuadro de la cámara con los rectángulos. El nodo dice si la cámara, la luz y los cuadros por segundo alcanzan |
| Se abre el centro de mando en `#/mapa` | Mapa de la ciudad con «Torre A · maqueta» en gris, «Sin línea base» |
| Se deja a la mano la medición grabada del plan B | Nada todavía |

Confirmar antes de presentar:
- Si hay lectura de acelerómetro o de phyphox para el paso 6. Si no la hay, el paso 6 se omite y no se menciona como hecho.
- Si la línea base de la versión de 3 minutos se tomó hoy, con la torre en el mismo estado.
- Qué estructura se usa. Si es la regla con una moneda y no la torre, leer la nota «Si se usa la regla» al final.

## Versión de 5 minutos

| Tiempo | Paso | Se dice | Se hace y se ve |
|---|---|---|---|
| 0:00 a 0:40 | Apertura | «El 19 de septiembre de 2017, un sismo de magnitud 7.1 ocurrió a unos 120 km de la ciudad. Se estima que colapsaron alrededor de 50 edificaciones. Después vino otra tarea: revisar las que quedaron en pie. Se generaron 11,780 cédulas de inspección rápida. El propio Instituto para la Seguridad de las Construcciones reportó falta de coordinación, revisiones duplicadas y brigadas sin técnicos especializados. La pregunta de ese día fue: ¿a cuál edificio voy primero?» | Portada o el mapa quieto. Nadie toca nada |
| 0:40 a 1:05 | La idea | «Una cuerda de guitarra tiene su nota. Si se afloja, suena más grave. Un edificio también tiene su nota: vibra a un ritmo propio. Si pierde rigidez, ese ritmo baja. Eso es de lo más estudiado en monitoreo de estructuras, y medirlo con video está publicado. Nosotros lo medimos con una cámara común. A eso le decimos tomarle el pulso.» | Quien presenta señala la torre y la cámara |
| 1:05 a 1:20 | 1 · Centro de mando | «Este es el centro de mando. Esta torre a escala es nuestro edificio. Está en gris porque todavía no la hemos medido. Gris no es verde: lo que no se ha medido no se pinta como si estuviera sin cambios.» | Mapa de la CDMX. «Torre A · maqueta» en gris, «Sin línea base». Lista de prioridad a un lado |
| 1:20 a 1:55 | 2 · Tomar el pulso | «Le tomamos el pulso sana. Cinco golpecitos, y la dejamos vibrar sola entre uno y otro.» Mientras mide: «Lo que ven es la vibración de cada piso. Al final sale su nota, con su margen de error.» Al guardar: «Esta es su referencia de hoy. Pasa a verde, que aquí quiere decir: sin cambio medible.» | Se pulsa «Tomar pulso». Cinco golpecitos suaves a la torre. En pantalla: la vibración por piso en vivo, la gráfica y el resultado con su incertidumbre. Se guarda como línea base. El edificio pasa a verde |
| 1:55 a 2:50 | 3 · Sismo y nueva medición | «Ahora tiembla.» Al registrar: «Todo pasa a gris. Después de un sismo, nada conserva su color de antes hasta volver a medirse.» Al sacudir: «La sacudimos hasta que se le aflojen las uniones.» Al volver a medir: «Otra vez cinco golpecitos. No medimos mientras se sacude: medimos antes y después, con la torre vibrando sola.» Al resultado: «Su nota cambió, y el edificio cambia de color en el mapa. Sube en la lista de lo que hay que revisar.» Se lee en voz alta el texto que salga en pantalla | Se pulsa «Registrar sismo»: todos en gris, «Pendiente de medir tras el sismo». Se sacude la torre hasta dañarla. Se pulsa «Tomar pulso» y se dan cinco golpecitos. En pantalla: la gráfica de antes y después, el edificio cambia de color sin recargar y la lista se reordena |
| 2:50 a 3:15 | 4 · Informe | «Esto es lo que recibe Protección Civil: el orden de inspección y el porqué de cada edificio, en lenguaje llano. Cada cifra dice de dónde sale. Y arriba, el aviso: es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.» | Se abre «Informe para Protección Civil». Orden de inspección, cifras con su origen y el aviso de tamizaje. Listo para imprimir |
| 3:15 a 3:55 | 5 · La cámara también se mueve | «La primera duda de cualquiera: ¿y si la cámara tiembla? Vamos a moverla a propósito.» Mientras mide: «Además de la torre, seguimos puntos que no deberían moverse. Si se mueven en la imagen, es la cámara, y ese movimiento se resta. También comparamos cada piso con el de abajo.» Al resultado: «Dos curvas. Sin corregir, el pulso se pierde. Corregida, se conserva.» | Una persona mueve suavemente el tripié. Otra pulsa «Tomar pulso» y da los golpecitos. En pantalla: la curva cruda sin pico claro o con un pico ajeno, y la compensada con el pico del edificio |
| 3:55 a 4:15 | 6 · Validación (solo si hay lectura de referencia) | «Comparamos la cámara contra un acelerómetro puesto en la torre. Esta es la diferencia entre los dos.» Se lee la diferencia que muestre la pantalla | Ficha del edificio: cámara contra acelerómetro, con la diferencia en Hz y en %. Si no se midió, la ficha dice «no medido» y este paso se salta |
| 4:15 a 5:00 | Límites y lo que pedimos | «Lo que vieron es el principio, en una estructura a escala que movimos a mano. Un edificio real vibra mucho menos, con el viento y el tráfico. Medir eso con cámaras que ya existen no está demostrado aquí. La nota de un edificio también cambia con la temperatura y con el peso que carga, y en estructuras grandes un daño importante puede moverla poco. Por eso pedimos un piloto: unos cuantos edificios públicos, acceso controlado a las cámaras que los ven y especialistas que comparen contra instrumentos. El C5 reportó 119,653 cámaras en junio de 2026. No sabemos todavía cuántas sirven para esto. El piloto lo diría. Pulso Urbano no decide si un edificio es seguro. Ayuda a decidir a cuál mandar primero al ingeniero.» | Vuelve al mapa, con el aviso de tamizaje visible |

Si el paso 6 se salta, sus 20 segundos se dan al cierre.

## Versión de 3 minutos

En esta versión los pasos 0 y 2 se hacen antes de subir. La torre ya tiene su línea base de hoy y está en verde. Se dice así, sin fingir que se midió en escena. El paso 6 no se presenta.

| Tiempo | Paso | Se dice | Se hace y se ve |
|---|---|---|---|
| 0:00 a 0:25 | Apertura | «Después del sismo del 19 de septiembre de 2017 hubo que revisar la ciudad edificio por edificio. Se generaron 11,780 cédulas de inspección rápida, y el propio Instituto para la Seguridad de las Construcciones reportó revisiones duplicadas y brigadas sin técnicos especializados. La pregunta era: ¿a cuál voy primero?» | Mapa quieto |
| 0:25 a 0:45 | La idea | «Una cuerda de guitarra que se afloja suena más grave. Un edificio que pierde rigidez también: su nota baja. La medimos con una cámara común.» | Se señala la torre y la cámara |
| 0:45 a 1:00 | 1 y 2 · Centro de mando, con la línea base ya tomada | «Este es el centro de mando. Esta torre a escala es nuestro edificio. Hoy, antes de empezar, le tomamos el pulso sana: cinco golpecitos. Por eso está en verde, que quiere decir sin cambio medible.» | Mapa de la CDMX con «Torre A · maqueta» en verde. Lista de prioridad a un lado |
| 1:00 a 1:55 | 3 · Sismo y nueva medición | «Ahora tiembla. Todo pasa a gris hasta volver a medirse.» Al sacudir: «La dañamos.» Al medir: «Cinco golpecitos, y la dejamos vibrar sola.» Al resultado: «Su nota cambió, y el edificio cambia de color en el mapa. Sube en la lista.» Se lee el texto que salga | «Registrar sismo»: todos en gris, «Pendiente de medir tras el sismo». Se sacude y se daña la torre. «Tomar pulso» y cinco golpecitos. Gráfica de antes y después, cambio de color sin recargar, lista reordenada |
| 1:55 a 2:10 | 4 · Informe | «Esto recibe Protección Civil: el orden de inspección y el porqué, con el aviso de que es tamizaje y no sustituye a un ingeniero.» | Se abre «Informe para Protección Civil» |
| 2:10 a 2:35 | 5 · La cámara también se mueve | «¿Y si la cámara tiembla? La movemos a propósito. Seguimos puntos fijos y restamos su movimiento. Sin corregir, el pulso se pierde. Corregida, se conserva.» | Una persona mueve el tripié, otra da los golpecitos. Curva cruda y curva compensada |
| 2:35 a 3:00 | Límites y lo que pedimos | «Esto es el principio, en una estructura a escala. En un edificio real no está demostrado aquí. Pedimos un piloto: unos cuantos edificios públicos, acceso controlado a las cámaras que los ven y especialistas que comparen contra instrumentos. No decide si un edificio es seguro. Ayuda a decidir a cuál ir primero.» | Vuelve al mapa, con el aviso de tamizaje visible |

Si el tiempo aprieta, el paso 5 se quita antes que el cierre. Los límites y la petición siempre se dicen.

## Qué decir según lo que salga

El color no se fuerza y no se repite una medición hasta que «salga bien». Como mucho se repite una vez, y se dice que se repite.

| Sale | Se dice |
|---|---|
| Amarillo, «Revisar pronto» | «Cambió de color: amarillo. La nota bajó más que el margen de error, pero no lo bastante para ponerla al frente de la fila. El sistema dice revisar pronto. Es lo que medimos y así se queda.» |
| Rojo, «Revisar primero» | «Cambió de color: rojo. La nota bajó con claridad, más allá del margen de error. El sistema la pone primero en la lista. No dice qué se rompió: dice a dónde mandar primero al ingeniero.» |
| Verde, «Sin cambio medible» (la nota no bajó) | «No cambió de color. La medición no encontró un cambio mayor que su margen de error. No lo vamos a forzar. Con este daño, el sistema no ve diferencia, y eso también es un resultado.» Si hay tiempo: «La dañamos un poco más y medimos una vez más.» Si no hay tiempo, o vuelve a salir verde: «Les mostramos una medición grabada, y la pantalla dice que es grabada.» |
| Gris, «Medición no concluyente» | «La medición salió con demasiado margen de error. El sistema no le pone color: prefiere decir que no sabe. La repetimos una vez.» Si se repite el gris, se pasa a la medición grabada |
| Aviso de medición rechazada (pocos golpes válidos, poca luz, puntos perdidos) | «El sistema rechazó la medición y dice por qué. Una medición mala no se guarda como buena. La repetimos una vez.» Se lee el motivo en pantalla |
| La nota subió (queda en verde con la nota «la frecuencia subió; revisar la línea base») | «La nota subió en lugar de bajar. El sistema no lo toma como daño y pide revisar la referencia. En esta maqueta puede pasar: el pegamento se sigue endureciendo.» Después, la medición grabada |
| La torre se cae | «Se cayó. Ya no hay nada que medir, y para eso no hace falta una cámara. El sistema sirve para lo que sigue en pie y no se ve a simple vista. Les mostramos una medición grabada de esta misma torre.» Se pasa al plan B |
| Falla la cámara, la luz o la laptop | «Pasamos a una medición grabada. No es una animación: es una medición real hecha antes, procesada por el mismo programa. La pantalla lo dice.» Se señala el rótulo «medición grabada el …» |

Con el plan B se sigue diciendo «cambia de color» y se lee el color que muestre la grabación. Nunca se presenta como si fuera en vivo.

## Si se usa la regla en lugar de la torre

«Hoy no medimos la torre, sino una regla sujeta a la mesa. Para cambiarle la nota le ponemos una moneda en la punta. Eso la baja por el peso añadido, no porque se haya dañado. Sirve para mostrar el principio: la cámara ve el cambio de nota.» No se dice «la dañamos».

## Cierre de una frase, por si cortan el tiempo

«Pulso Urbano le toma el pulso a un edificio con una cámara y ordena la lista de inspección. Es tamizaje, no certifica nada, y pedimos un piloto para probarlo en edificios reales.»
