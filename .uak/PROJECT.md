# PROJECT · Pulso Urbano (sprint mode)

> uak reads the flat fields of the last block from the remote `main`, so a stale worktree can never change permissions.
> La idea completa está en `IDEA.md`. La base de conocimiento del equipo: https://github.com/devmoraless/base_conocimiento

## Event
| Field | Value |
|---|---|
| Event / challenge | Presentación de Pulso Urbano ante la Jefa de Gobierno de la CDMX, domingo 13 dic 2026. URL oficial: no compartida con el planificador (por validar) |
| Start | 2026-12-12 02:00 America/Mexico_City |
| Official deadline | 2026-12-12 12:00 America/Mexico_City (límite interno del equipo: todo listo el sábado a mediodía; un humano lo mueve con `uak clock … --write`) · plataformas: repo `JoahanMorales/frecuencIA` |
| Design lock | lo antes posible; el reloj marcaba 02:30 (las rondas de diseño corren sin humano, ver Reglas de esta ejecución) |
| First claim by | de inmediato (el reloj marcaba 02:48) |
| Walking skeleton | 2026-12-12 04:00 |
| Plan-B video | 2026-12-12 07:00 (lo graba un humano al despertar) |
| Freeze | 2026-12-12 10:30 → `Freeze-Epoch` (después solo tareas `Freeze-Allowed: yes` o `uak allow` de un humano) |
| Clean rehearsal / plan B | 2026-12-12 11:12 |
| Internal submission | 2026-12-12 11:36 |
| Humans | Joahan: responsable del repo, llaves y entrega · 2 personas más (se registran al entrar) · submission owner: Joahan |
| Agents | Hasta 2 por humano. Nombre: `<humano>-1`, `<humano>-2` (p. ej. `joahan-1`). Herramientas previstas: Claude Code, Codex, Devin |
| Machines | 2 macOS, 1 Windows (Git Bash, repo fuera de OneDrive/Dropbox). La Jetson Nano no se toca hasta que el equipo lo pida |

## Official rubric (weights sum to 100)
No hay rúbrica oficial compartida. Estos son criterios de trabajo del planificador (IDEA.md §8), no oficiales.
| ID | Criterion | Weight | Evidence in the demo |
|---|---|---:|---|
| C1 | La demo funciona en vivo, de la cámara al mapa | 35 | Pasos 2 y 3 del flujo; prueba de punta a punta |
| C2 | Claro y útil para Protección Civil | 25 | Mapa, lista de prioridad, informe |
| C3 | Credibilidad técnica y honestidad | 25 | Compensación de cámara, incertidumbre, estado gris, aviso de tamizaje |
| C4 | Viable como piloto para la ciudad | 15 | Landing, guion, propuesta al gobierno |

## Event rules
| Topic | Confirmed rule | Source |
|---|---|---|
| AI use / prior code | Sin regla conocida (por validar con la organizadora) | - |
| Data and licenses | OpenStreetMap exige atribución (ODbL). Ningún código de santiaguito.cl se copia (sin licencia) | base de conocimiento, `notas/simulacion-sismo-cdmx.md` |
| Pitch and video limits | Propuesta del equipo: 3 a 5 min; no confirmado, ni si hay pantalla o proyector | base de conocimiento, `notas/pregunta-proyector.md` |
| Repository requirements and disqualification rules | Sin regla conocida | - |
| Sponsor requirements | Ninguno conocido | - |

## Reglas de esta ejecución (las fijó el humano responsable el 12 dic 2026)
1. **Honestidad ante gobierno.** Pulso Urbano es tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural. Ninguna pantalla, texto o documento dice otra cosa. Ningún edificio real con nombre aparece marcado como dañado.
2. **Que la demo funcione en vivo y sin fallar vale más que cualquier función extra.** Siempre queda un plan B con una medición grabada.
3. **Hardware fuera de alcance hasta que un humano lo pida:** nada de código específico de la Jetson, Arduino, servo, mesa o MPU6050. El motor de medición es Python portable que corre en macOS y Windows con una cámara web o un archivo de video.
4. **Autonomía nocturna.** Los humanos duermen. Los agentes reclaman, prueban, revisan entre sí y hacen merge sin esperar a una persona (`Autonomy: yes`, `Auto-Merge: yes`, `Review-Mode: claims`). Lo que solo un humano puede hacer (llaves, cuentas, `uak allow`) se deja en `uak msg human` y el agente sigue con otra tarea; nunca se detiene a esperar.
5. **Diseño sin humano presente.** El humano pidió rondas más completas porque no podrá elegir mirando. La tarea de rondas hace: una ronda de 8 variantes del landing y una ronda criada de 4 a partir de las 2 mejores (una segunda ronda criada solo si la primera salió parecida entre sí y quedan más de 5 h para el límite). En cada ronda puntúa todas las variantes (legibilidad en proyector a 1280×720, que se distinga con el logo tapado, que encaje con un centro de mando de Protección Civil, cero rasgos de interfaz genérica) con el subagente `design-critic`, y registra la elección y sus puntajes con `uak decision`. Los humanos pueden cambiarla al despertar con `uak design pick`.
6. **Interfaz en español, sin emojis ni texto de relleno.** Cada número en pantalla tiene origen; lo no medido dice «no medido».
7. **Commits y PR sin atribución a ninguna IA** (ni coautor, ni «Generated with», ni enlaces de sesión).
8. **El repositorio es público:** nada de datos personales ni llaves; la rama `claims` y la caja negra también son públicas.
9. Los tres sistemas (macOS, Windows, Linux de los agentes en la nube) deben poder correr las pruebas: rutas con `pathlib`, sin comandos solo de Unix en el código del producto.

## Plan B
- La misma tubería procesa un video grabado de una medición real (`python -m pulso.nodo --archivo …`); la pantalla dice que es una medición grabada.
- Video de la demo completa en `docs/demo/plan-b.mp4`, grabado por un humano (v1 a las 07:00, final a las 11:12). Se usa si falla la cámara, la luz o la maqueta.

## Executable config
A human sets `yes`. A missing field means `no`.

```text
Mode: sprint
Backlog-Proposed-Epoch: 0
Backlog-Approved: yes
Autonomy: yes
Auto-Merge: yes
Review-Mode: claims
Plan-Channel: claims
Freeze-Epoch: 1797093000
Lease-Seconds: 2700
Review-Lease-Seconds: 14400
Events-Per-Session: 100
Checkpoint-Percent: 60
Merge-Lease-Seconds: 1800
Merge-Wait-Seconds: 180
Merge-Adopt-Seconds: 300
Max-Parallel-Subagents: 4
Opus-Subagents-Per-Session: 2
Pace: auto
Subagent-Hard-Cap: 6
Strong-Hard-Cap: 3
Subagents-Per-Session: 40
Subagents-Per-Machine: 8
Subagent-Burst-Per-Minute: 6
Max-Worktree-Agents: 6
Blackbox: on
Live-URL: -
Additive-Paths: -
UI-Paths: web/src/features/, web/src/lib/ui/
Test-First: yes
```
Start-Epoch: 1797062400
Deadline-Epoch: 1797098400
