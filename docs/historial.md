# Historial de un edificio · `GET /api/edificios/{id}/historial`

Todas las pruebas de un edificio, de la más antigua a la más reciente, con la caída acumulada de su frecuencia y un resumen. La consume la pantalla «Tomar pulso» (PU-038). Ningún número de esa pantalla se calcula en la capa web: todos salen de esta respuesta.

Es tamizaje para priorizar inspecciones. Una caída de frecuencia no certifica daño y una frecuencia estable no certifica que el edificio sea seguro.

Código: `app/routers/historial.py` (ruta y esquema de la respuesta) y `app/services/historial.py` (cálculo). Pruebas: `app/tests/test_historial.py`.

## Petición

| Parámetro | Tipo | Notas |
|---|---|---|
| `id` (ruta) | cadena | Edificio. Si no existe: 404 con `{"detail": "No existe el edificio …"}` |
| `desde` (consulta, opcional) | tiempo UTC | Solo mediciones con `tomada_en` ≥ `desde` |
| `hasta` (consulta, opcional) | tiempo UTC | Solo mediciones con `tomada_en` ≤ `hasta` |

Los tiempos siguen `docs/CONTRATO.md` §1: ISO 8601 con zona explícita (`2026-12-12T00:00:00Z`); otra zona se convierte a UTC y un tiempo sin zona responde 422. En una URL el signo `+` de una zona se escribe `%2B`.

Sin mediciones en la ventana la respuesta es 200 con `serie: []` y `resumen: null`.

## Respuesta

| Campo | Tipo | Notas |
|---|---|---|
| `edificio_id` | cadena | |
| `desde`, `hasta` | tiempo UTC o `null` | El filtro recibido, ya en UTC |
| `linea_base_id` | cadena o `null` | La línea base actual del edificio, la que usa `estado` |
| `demo_data` | booleano | Verdadero si alguna medición de `serie` es sintética o del simulacro |
| `serie[]` | lista | Una entrada por medición, aceptada o rechazada, ordenada por `tomada_en` |
| `eventos[]` | lista de EventoSismico | Los eventos con `iniciado_en` dentro de la ventana, del más antiguo al más reciente. Los eventos son de toda la ciudad, no del edificio |
| `resumen` | objeto o `null` | `null` solo si `serie` está vacía |

### Cada entrada de `serie`

| Campo | Tipo | Notas |
|---|---|---|
| `medicion_id` | cadena | `id` de la Medicion |
| `tomada_en` | tiempo UTC | La hora de la prueba |
| `origen` | `camara` · `archivo` · `sintetico` | |
| `demo_data` | booleano | La pantalla la rotula si es verdadero |
| `f0_hz` | número o `null` | `null` si la medición rechazada no dio frecuencia |
| `incertidumbre_hz` | número o `null` | 1 sigma entre golpes |
| `aceptada` | booleano | |
| `motivo_rechazo` | cadena o `null` | En español; `null` si es aceptada |
| `evento_id` | cadena o `null` | El evento abierto cuando el servidor la recibió |
| `caida_desde_inicio_pct` | número o `null` | Contra la primera aceptada de la ventana. En esa primera es `0.0` (calculada). `null` en las rechazadas |
| `u_desde_inicio_pct` | número o `null` | Incertidumbre de esa caída. `null` en la primera aceptada y en las rechazadas |
| `caida_desde_anterior_pct` | número o `null` | Contra la aceptada anterior de la ventana. `null` en la primera aceptada y en las rechazadas |
| `u_desde_anterior_pct` | número o `null` | Incertidumbre de esa caída |
| `estado` | objeto | El semáforo del edificio justo después de esta medición: `color`, `caida_pct`, `u_pct`, `texto`, `nota` y `calculado_con: {linea_base_id, medicion_id}`, con el significado de `Estado` en `docs/CONTRATO.md` (sin `edificio_id` ni `prioridad`) |

### `resumen`

| Campo | Tipo | Notas |
|---|---|---|
| `primera`, `ultima` | objeto o `null` | Primera y última medición aceptada de la ventana: `{medicion_id, tomada_en, f0_hz, incertidumbre_hz}`. `null` si no hay ninguna aceptada |
| `caida_total_pct` | número o `null` | Caída de `ultima` contra `primera`. `null` con menos de dos aceptadas: con una sola prueba no hay caída que medir |
| `u_caida_total_pct` | número o `null` | Incertidumbre propagada de esa caída, en puntos porcentuales |
| `caida_total_hz` | número o `null` | `primera.f0_hz − ultima.f0_hz`, tres decimales. Negativa si la frecuencia subió |
| `incertidumbre_caida_total_hz` | número o `null` | Incertidumbre propagada de esa diferencia, tres decimales |
| `aceptadas`, `rechazadas` | entero | Conteo dentro de la ventana |
| `eventos_en_medio` | entero | Eventos sísmicos con `primera.tomada_en` < `iniciado_en` ≤ `ultima.tomada_en`. `0` con menos de dos aceptadas |
| `nota` | cadena o `null` | «la frecuencia subió; revisar la línea base» si `caida_total_pct` < −5; si no, `null` |

## Cómo se calcula

**Caída entre dos frecuencias.** Para una medición de referencia `a` y otra posterior `b`, ambas aceptadas:

```
caida_pct = 100 · (f_a − f_b) / f_a
```

**Incertidumbre propagada.** Las dos incertidumbres son independientes (cada una es la desviación estándar entre golpes de su propia medición, 1 sigma), así que se suman en cuadratura:

```
incertidumbre de la diferencia (Hz) = √(u_a² + u_b²)
u_pct = 100 · √(u_a² + u_b²) / f_a
```

Es la misma fórmula de `u_pct` del semáforo (`docs/CONTRATO.md`, Estado). Trata `f_a` del denominador como exacta: la propagación completa del cociente sería `100 · √((f_b/f_a)² · u_a² + u_b²) / f_a`, que es igual o menor cuando la frecuencia bajó, de modo que la fórmula usada no subestima la incertidumbre de una caída. Si la frecuencia subió, la subestima un poco (con una subida de 10 %, alrededor de 5 % de su valor).

Las dos cifras van con un decimal. No se reimplementan aquí: cada par se pasa a `semaforo.clasificar(f_a, u_a, f_b, u_b)` y se toman su `caida_pct` y su `u_pct`, con el mismo redondeo que el mapa.

**Las rechazadas** aparecen en la serie con `aceptada: false` y su motivo, pero no son referencia ni término de ninguna caída, aunque traigan `f0_hz`. Tampoco cambian el color: su `estado` es el que ya tenía el edificio.

**`estado` de cada entrada.** Es `semaforo.clasificar` contra la línea base actual del edificio, repitiendo la regla del almacén: una medición recibida con un evento abierto (`evento_id` con valor) se compara solo con las aceptadas de ese evento hasta ese momento, y si no hay ninguna es «Pendiente de medir tras el sismo»; fuera de un evento cuenta la última aceptada hasta ese momento. Se calcula con toda la historia del edificio, no solo con la ventana. `estado.caida_pct` es contra la línea base; `caida_desde_inicio_pct` es contra la primera aceptada de la ventana. Coinciden solo si esa primera es la línea base.

**Una subida de frecuencia** de más de 5 % respecto al inicio lleva en `resumen.nota` el texto del semáforo (`semaforo.NOTA_FRECUENCIA_SUBIO`, umbral `semaforo.UMBRAL_SUBIDA_PCT`). No es una mejora del edificio: lo más probable es que la primera medición no sirva de referencia. La pantalla muestra la nota tal cual.

## Límites conocidos

- **Con filtro, «inicio» es la primera aceptada de la ventana**, no la primera de toda la vida del edificio. Sin filtro son la misma. Así `resumen.primera` es siempre la referencia de `caida_desde_inicio_pct` y la pantalla puede pedir «el día de hoy» y leer la caída del día.
- **El almacén no guarda cuándo se fijó la línea base ni las anteriores.** `estado` usa la línea base actual para todas las entradas, también para las anteriores a ella. Si la línea base cambió durante el día, los estados de antes del cambio no son los que se vieron en el mapa en ese momento.
- **La serie se ordena por `tomada_en`**; el estado actual del edificio (`GET /api/edificios`) usa el orden de llegada al servidor. Si una medición llega tarde con una hora anterior, la última entrada de la serie puede no ser la que colorea el mapa.
- **Los umbrales del semáforo son de demostración, sin calibrar.**

## Ejemplo

Salida real de la ruta con cuatro mediciones sintéticas (`origen: sintetico`, `demo_data: true`) y un evento abierto a las 10:30, pedida con `?desde=2026-12-12T00:00:00Z&hasta=2026-12-12T23:59:59Z`. Las cifras son del caso de prueba, no de un edificio real.

```json
{
  "edificio_id": "edi-torre-a",
  "desde": "2026-12-12T00:00:00Z",
  "hasta": "2026-12-12T23:59:59Z",
  "linea_base_id": "med-15f2a484ee26",
  "demo_data": true,
  "serie": [
    {
      "medicion_id": "med-15f2a484ee26",
      "tomada_en": "2026-12-12T08:00:00Z",
      "origen": "sintetico",
      "demo_data": true,
      "f0_hz": 4.2,
      "incertidumbre_hz": 0.05,
      "aceptada": true,
      "motivo_rechazo": null,
      "evento_id": null,
      "caida_desde_inicio_pct": 0.0,
      "u_desde_inicio_pct": null,
      "caida_desde_anterior_pct": null,
      "u_desde_anterior_pct": null,
      "estado": {
        "color": "verde",
        "caida_pct": 0.0,
        "u_pct": 1.7,
        "texto": "Sin cambio medible",
        "nota": null,
        "calculado_con": {
          "linea_base_id": "med-15f2a484ee26",
          "medicion_id": "med-15f2a484ee26"
        }
      }
    },
    {
      "medicion_id": "med-c1480c51564b",
      "tomada_en": "2026-12-12T09:00:00Z",
      "origen": "sintetico",
      "demo_data": true,
      "f0_hz": 4.1,
      "incertidumbre_hz": 0.05,
      "aceptada": true,
      "motivo_rechazo": null,
      "evento_id": null,
      "caida_desde_inicio_pct": 2.4,
      "u_desde_inicio_pct": 1.7,
      "caida_desde_anterior_pct": 2.4,
      "u_desde_anterior_pct": 1.7,
      "estado": {
        "color": "verde",
        "caida_pct": 2.4,
        "u_pct": 1.7,
        "texto": "Sin cambio medible",
        "nota": null,
        "calculado_con": {
          "linea_base_id": "med-15f2a484ee26",
          "medicion_id": "med-c1480c51564b"
        }
      }
    },
    {
      "medicion_id": "med-8206f223c6a8",
      "tomada_en": "2026-12-12T10:40:00Z",
      "origen": "sintetico",
      "demo_data": true,
      "f0_hz": null,
      "incertidumbre_hz": null,
      "aceptada": false,
      "motivo_rechazo": "La cámara se movió durante la medición.",
      "evento_id": "evt-8b7c5f73f489",
      "caida_desde_inicio_pct": null,
      "u_desde_inicio_pct": null,
      "caida_desde_anterior_pct": null,
      "u_desde_anterior_pct": null,
      "estado": {
        "color": "gris",
        "caida_pct": null,
        "u_pct": null,
        "texto": "Pendiente de medir tras el sismo",
        "nota": null,
        "calculado_con": {
          "linea_base_id": "med-15f2a484ee26",
          "medicion_id": null
        }
      }
    },
    {
      "medicion_id": "med-7af3ca512cc1",
      "tomada_en": "2026-12-12T11:00:00Z",
      "origen": "sintetico",
      "demo_data": true,
      "f0_hz": 3.4,
      "incertidumbre_hz": 0.05,
      "aceptada": true,
      "motivo_rechazo": null,
      "evento_id": "evt-8b7c5f73f489",
      "caida_desde_inicio_pct": 19.0,
      "u_desde_inicio_pct": 1.7,
      "caida_desde_anterior_pct": 17.1,
      "u_desde_anterior_pct": 1.7,
      "estado": {
        "color": "rojo",
        "caida_pct": 19.0,
        "u_pct": 1.7,
        "texto": "Revisar primero",
        "nota": null,
        "calculado_con": {
          "linea_base_id": "med-15f2a484ee26",
          "medicion_id": "med-7af3ca512cc1"
        }
      }
    }
  ],
  "eventos": [
    {
      "nombre": "Simulacro de sismo",
      "id": "evt-8b7c5f73f489",
      "iniciado_en": "2026-12-12T10:30:00Z",
      "cerrado_en": null
    }
  ],
  "resumen": {
    "primera": {
      "medicion_id": "med-15f2a484ee26",
      "tomada_en": "2026-12-12T08:00:00Z",
      "f0_hz": 4.2,
      "incertidumbre_hz": 0.05
    },
    "ultima": {
      "medicion_id": "med-7af3ca512cc1",
      "tomada_en": "2026-12-12T11:00:00Z",
      "f0_hz": 3.4,
      "incertidumbre_hz": 0.05
    },
    "caida_total_pct": 19.0,
    "u_caida_total_pct": 1.7,
    "caida_total_hz": 0.8,
    "incertidumbre_caida_total_hz": 0.071,
    "aceptadas": 3,
    "rechazadas": 1,
    "eventos_en_medio": 1,
    "nota": null
  }
}
```
