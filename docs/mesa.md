# Mesa sísmica

La mesa que sacude la torre en la demo es un servidor aparte: una Jetson con un Arduino por USB.
Tiene su propia página (en el puerto 5000 de la Jetson) y sigue funcionando sin esta app.
Aquí el servidor solo **reenvía** las órdenes, para que el sismo se lance desde el centro de mando.

No hay mesa simulada: si no está configurada o no responde, las rutas lo dicen con el motivo.

## Configuración (solo en `.env`)

| Variable | Qué es |
|---|---|
| `MESA_URL` | Dirección del servidor de la mesa, por ejemplo `http://<ip-de-la-jetson>:5000`. Vacía: la mesa queda «no disponible». |
| `MESA_TOKEN` | Clave de la mesa, si la tiene. Viaja a la mesa en el encabezado `X-Token`; nunca llega al navegador ni aparece en una respuesta. |

## Rutas

| Ruta | Cuerpo | Respuesta |
|---|---|---|
| `GET /api/mesa/estado` | - | `MesaEstado`. Siempre 200. |
| `POST /api/mesa/sismo` | `{"intensidad": 1..10, "segundos": 3..120}` | `{"ok": true}` |
| `POST /api/mesa/escenario` | `{"nombre": "replicas" \| "premonitor" \| "cercano" \| "lejano", "intensidad": 1..10, "segundos": 3..120}` | `{"ok": true}` |
| `POST /api/mesa/parar` | - | `{"ok": true}`. Corta el sismo y cualquier escenario en curso. |

Un valor fuera de rango o un escenario desconocido responde 422 y no llega a la mesa.
Una orden que no se cumplió responde **503** con el motivo en `detail`, en español:
mesa sin configurar, mesa que no responde en 3 s, clave rechazada, Arduino desconectado,
o servidor de la mesa sin escenarios (versión anterior).

## `MesaEstado`

| Campo | Tipo | Significado |
|---|---|---|
| `disponible` | bool | La mesa respondió. Con `false`, el resto va en `null` o `false`. |
| `motivo` | texto o `null` | Por qué no está disponible. |
| `arduino_conectado` | bool | La Jetson tiene abierto el puerto del Arduino. |
| `temblando` | bool | Hay un sismo en curso. |
| `intensidad` | 1..10 o `null` | Nivel del último sismo pedido. |
| `segundos` | entero o `null` | Duración pedida del último sismo. |
| `transcurrido_s` | número o `null` | Segundos del sismo en curso. |
| `fuerza_pct`, `motor_pct` | 0..100 o `null` | Lo que reporta el Arduino mientras tiembla. |
| `escenario`, `fase`, `fases` | texto y enteros, o `null` | Secuencia en curso (por ejemplo, principal y réplicas) y en qué parte va. |

## Qué es la intensidad

Es el **nivel de la mesa, de 1 a 10**: cuánto empuja el motor. No es magnitud ni escala de Richter,
y no está calibrado contra una aceleración real. En pantalla se rotula así.

Los escenarios son secuencias de sismos de la mesa (aviso, principal, réplicas). No reproducen el
registro de ningún sismo real.
