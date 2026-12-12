# Reglas de las rondas de diseño · Pulso Urbano (PU-003)

Valen para toda variante de toda ronda. Mandan sobre `brief.md` y sobre `TASK.md` cuando chocan.
Las fijó el agente de la tarea a partir de `IDEA.md` y de `.uak/PROJECT.md` §Reglas de esta ejecución.

## Qué es el producto (para no inventar)
Pulso Urbano es un centro de mando para Protección Civil de la CDMX. Después de un sismo dice qué edificios
revisar primero: una cámara mide cuánto bajó la frecuencia natural de cada edificio respecto a su línea base.
La demo del domingo: una torre a escala de palitos de paleta (3 pisos, unos 35 cm) recibe cinco golpecitos, se
le toma el pulso, se daña, se vuelve a medir, y su punto cambia de color en el mapa de la ciudad; sale el informe
de inspección. Público: la Jefa de Gobierno y su equipo, en proyector.

## Honestidad (un incumplimiento descalifica la variante)
1. Es tamizaje para priorizar inspecciones. Ningún texto dice que un edificio es seguro, ni «detecta daño»,
   ni «diagnóstico». El aviso va en la página, completo y legible:
   «Tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.»
2. Ninguna cifra de `IDEA.md` §10 aparece (ni M7.1, ni 57 gal, ni 120 km, ni 1985, ni conteos de edificios o
   cámaras): su fuente está por confirmar. El «proof number» del brief se omite. No inventes cifras, citas ni URLs.
3. Los ejemplos 4.2 Hz, 3.4 Hz, 3.9 Hz y ± 0.05 son del caso sintético de las pruebas: no aparecen como resultado.
   La frecuencia de la torre real no se conoce. Una gráfica de espectro o de vibración se dibuja sin valores
   medidos (ejes con «frecuencia», «antes», «después») y lleva el rótulo «Ilustración del método, no una medición».
4. Números que sí puedes usar, porque son reglas del producto (IDEA §5) y no mediciones: 5 golpecitos por pulso;
   ventana de 20 s; torre de 3 pisos; una zona por piso y 3 o más de referencia; cuatro estados del semáforo;
   umbrales de caída de 5 % y 15 %, siempre rotulados «umbrales de demostración, sin calibrar»; banda de
   búsqueda de 0.5 a 12 Hz; se rechaza una medición con menos de 25 cuadros por segundo o menos de 3 golpes válidos.
5. Ningún edificio real con nombre aparece marcado. El edificio medido es «Torre A · maqueta». Si dibujas más
   puntos en el mapa se llaman «Edificio simulado 07» y dicen «simulado».
6. No se afirma que el método ya funcione en edificios reales con cámaras existentes: el prototipo demuestra el
   principio en una estructura a escala; el piloto lo validaría. Tampoco se afirma que «nadie lo usa» ni que
   «pocos edificios tienen sensores» (por verificar).
7. Del nodo solo salen números; no se guarda ni se sube video. Se puede decir.

## Semáforo (textos exactos; verde, amarillo y rojo SOLO aquí)
- Gris: «Sin línea base» · «Pendiente de medir tras el sismo» · «Medición no concluyente»
- Verde: «Sin cambio medible» · Amarillo: «Revisar pronto» · Rojo: «Revisar primero»
- Cada estado lleva texto o forma además del color. Ningún otro elemento de la página usa verde, amarillo ni rojo.
  El coral de marca (#F2685A) no se usa como «rojo» ni pegado al rojo del semáforo.
- El color que sale es el medido: el guion dice «cambia de color», nunca «se pone en rojo» como promesa.

## Marca
- Nombre: Pulso Urbano. Lema: «Le tomamos el pulso a los edificios.»
- Morado #3E108A (el equipo dijo «morado, no azul») y acento coral #F2685A. Nada de azul como color de marca.
- No hay logo todavía: el nombre se compone con la tipografía de la variante.

## Lo que el equipo ya rechazó (prohibido)
- Ruido de pixeles en vistas lejanas (nada de grano, nubes de puntos ruidosas ni «estática»).
- Edificios deformados por exagerar el movimiento (la torre oscila poco; no se dobla como gelatina).
- Una ciudad inventada que no se parece a la CDMX. Si hay mapa, es el contorno reconocible de la CDMX
  (más alta que ancha, estrecha al norte, ancha al sur) o una retícula claramente esquemática rotulada
  como esquema; nunca rascacielos genéricos ni una ciudad 3D inventada.
- Animaciones que se leen como bandas y no como ondas: una onda es una línea continua que oscila y se amortigua.

## Imágenes
El producto aún no existe: no hay captura real. No construyas un tablero falso con divs que finja ser la
captura del producto. Recrea el tema: la torre de palitos, la cámara en su tripié, la oscilación amortiguada
tras cada golpecito, el pico del espectro que se corre a la izquierda, el punto que cambia de color sobre el
contorno de la CDMX. Si tu gen de imagen pide «captura» o «video», dilo en un comentario al inicio y usa el
dibujo vectorial o la escena. Sin fotos de archivo ni imágenes de terceros.

## Texto
- Todo en español de México, con acentos correctos, voz activa, sin relleno («potencia», «revoluciona», «impulsa»).
- Sin emojis. Sin flechas «→» pegadas a botones o enlaces. Sin etiquetas en MAYÚSCULAS espaciadas sobre cada
  título. Sin cadenas «A · B · C». Sin una sola palabra del titular en otro color o en cursiva.
- Titular de 8 palabras o menos, en palabras de la coordinadora. Ejemplos de tono (escribe el tuyo):
  «Después del sismo, qué edificio revisar primero».
- La petición (`Ask`) falta en IDEA.md: no inventes «contáctanos» ni «solicita un piloto». La acción principal
  es un enlace al producto: «Abrir el centro de mando» con `href="#/mapa"`; la secundaria, «Ver cómo se toma el pulso»
  que baja a la sección de pasos.
- Secciones (7 como máximo): héroe; cómo funciona (los pasos del brief, agrupados en 3 o 4); el semáforo y sus
  reglas; qué es y qué no es (honestidad: tamizaje, prototipo a escala, qué validaría el piloto); para quién
  (las 4 personas); cierre con la acción y el pie (OpenStreetMap se cita solo si usas sus teselas; no las uses).

## Forma
- Un solo `index.html` estático. Sin red salvo Google Fonts del genoma (y el CDN de three.js si tu gen lo pide).
- Se juzga a 1280×720 en proyector: el héroe completo sobre el pliegue, texto del héroe de 18 px o más,
  contraste AA de sobra. Luego 1920 y 390 sin desplazamiento horizontal.
- El héroe corre solo, en un ciclo de 10 a 15 s, y cuenta: golpecito, oscilación, medición, sismo, nueva
  medición, el punto cambia de color. `prefers-reduced-motion` muestra un cuadro fijo completo (el final del ciclo).
  La captura se toma con movimiento reducido: ese cuadro fijo es lo que se juzga, cuídalo.
- Sin resplandores, neón, neblina de degradados, degradado morado-azul, vidrio en todo, ni tarjetas iguales en fila.
- Cuatro criterios con los que se puntúa (0 a 10 cada uno): legibilidad en proyector a 1280×720; que se distinga
  con el nombre tapado; que encaje con un centro de mando de Protección Civil; cero rasgos de interfaz genérica.

## Lecciones de la ronda 1 (valen para la ronda criada)
Ganó R1/v7 (diorama de papel recortado: brigadista, torre, cámara, ondas y mapa en un cuadro; aviso de tamizaje
en el héroe). Segundo, R1/v6 (letrero esmaltado sobre muro oscuro). Lo que los dos jueces castigaron:
- Fondo crema, tarjetas redondeadas iguales, vidrio, mono en todo, titular centrado sobre el escenario, fila de
  tres cifras bajo el titular, titular partido en 4 o 5 líneas (máximo 3 a 1280), botones píldora.
- Aire festivo o de juguete: esto lo ve la Jefa de Gobierno en un centro de mando.
- Cuadros fijos que no muestran el final: en cualquier instante, y con movimiento reducido, se ve el estado
  final (pico corrido, punto que ya cambió de color con su texto).
- Marcos que fingen ser la pantalla del producto.
Lo que funcionó y se conserva: la historia en cuatro pasos rotulados sobre la escena; «antes» y «después» en la
misma gráfica; el punto «Torre A · maqueta» con su estado en texto; el aviso de tamizaje completo dentro del héroe;
formas distintas por estado (círculo, triángulo, cuadrado) además del color.
Si tu genoma es hijo de una variante (`from` en `genome.json`), abre el `index.html` y el `1280.png` de su madre,
parte de su dibujo y su texto, cambia el gen mutado de verdad y corrige lo que se le criticó
(`R1/puntajes.md` y `R1/puntajes-critico.md`). Si eres comodín, no copies a las madres: trae otra composición,
pero cumple estas lecciones. Mantén la página en menos de 4000 px de alto a 390 de ancho.
