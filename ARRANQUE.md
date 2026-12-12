# Arranque · cómo meter a tus agentes a trabajar

Para las tres personas del equipo y para cualquier agente (Claude Code, Codex, Devin). Cinco minutos por laptop.

## Qué leer (personas y agentes), en este orden
1. `IDEA.md`: qué construimos y por qué. §5 y §9 mandan.
2. `.uak/PROJECT.md` §Reglas de esta ejecución: las nueve reglas de esta noche.
3. `AGENTS.md`: cómo trabaja un agente con el kit (reclamar, probar primero, revisar, merge).
4. `.uak/TASKS.md`: las 28 tareas. `bash .uak/bin/uak graph` las muestra por olas.
5. La base de conocimiento de la idea: https://github.com/devmoraless/base_conocimiento (`notas/pulso-urbano.md`).

## Cada laptop, una vez
```bash
git config --global user.name "Tu Nombre" && git config --global user.email tu@correo
gh auth login                       # token con permiso de Pull requests: write
git clone https://github.com/JoahanMorales/frecuencIA && cd frecuencIA
bash .uak/bin/doctor --fix          # hasta ver DOCTOR PASS
```
- **Windows:** todo en Git Bash, con el repo fuera de OneDrive o Dropbox. Instala `uv` y Node 20 o más.
- **macOS:** `brew install uv node` si faltan.
- Claude Code: la primera vez abre `claude` en la carpeta, acepta la confianza y el servidor MCP `uak` (o recházalo; la línea de comandos hace lo mismo).
- Codex: confía en el proyecto una vez para que carguen `.codex/config.toml` y los hooks.

## Poner a un agente a trabajar
Cada persona usa a lo más 2 agentes, con nombres `<tunombre>-1` y `<tunombre>-2`. Un agente = una tarea viva.

Una tarea, de principio a revisión (sustituye `ID` por lo que diga `bash .uak/bin/uak next`):
```bash
claude -p "/uak-start ID. Then do not stop: write the task's Tests and see them fail (uak red ID), run /uak-loop on every criterion until Verify is green, commit and push, and ship with uak done ID --pr URL --evidence '...'. Stop only when the task is in REVIEW or BLOCKED, and say which." --permission-mode acceptEdits
```
Codex: `codex exec '$uak-start ID. Then do not stop: ...'` con el mismo texto (comillas simples).

Toda la noche, sin nadie mirando (un ciclo por agente; cada vuelta toma la siguiente tarea o una revisión pendiente):
```bash
export UAK_AGENT=<tunombre>-1
while true; do
  claude -p "Run bash .uak/bin/uak next and follow its Next. If it offers a review, do it with /uak-review. If it offers a task, run /uak-start on it and do not stop: Tests first (uak red), /uak-loop until Verify is green, commit, push, uak done, then merge it with uak merge once approved. If uak next offers nothing, say IDLE and stop. Never wait for a human: leave what only a human can do in uak msg human and take other work." --permission-mode acceptEdits
  sleep 60
done
```
**Devin:** dale el repo y este mensaje: «Lee `ARRANQUE.md` y `AGENTS.md`. Tu identidad es `<tunombre>-2`: antepón `UAK_AGENT=<tunombre>-2` a cada comando `uak` fuera de un worktree. Corre `bash .uak/bin/doctor --fix`, luego `bash .uak/bin/uak next` y sigue su `Next` en ciclo, con las mismas reglas del párrafo anterior. No pidas llaves ni crees cuentas.»

## Quién toma qué
`uak next` reparte solo. Recomendación para no esperar: el primer agente que entre toma **PU-001** (esqueleto); el agente más fuerte en diseño toma **PU-003** (rondas de diseño, 75 min, sin humano); los demás toman PU-002, PU-004, PU-005, PU-006, PU-007 y PU-008. Las revisiones se reparten entre agentes: el revisor nunca es el autor.

## Lo que solo hace una persona
| Qué | Cómo |
|---|---|
| Ver el avance sin preguntarle a los agentes | `bash .uak/bin/uak dash --watch --open` |
| Tu cola (decisiones, bloqueos) al despertar | `bash .uak/bin/uak digest` |
| Llave de Claude para el informe (opcional: sin ella sale por plantilla) | `ANTHROPIC_API_KEY=…` en `.env`, desde tu editor. Nunca en el chat de un agente |
| Cambiar el diseño que eligieron los agentes | `bash .uak/bin/uak design pick R<k>` |
| Mover la hora límite | `bash .uak/bin/uak clock "2026-12-12 02:00" "NUEVA FECHA HH:MM" America/Mexico_City --write`, commit y push a main |
| Dejar trabajar una tarea después del congelamiento (sábado 10:30) | `UAK_HUMAN=<tunombre> bash .uak/bin/uak allow ID --reason "…"` |
| Grabar el video del plan B y ensayar con la maqueta | A mano, sábado 07:00 y 11:12 |
| Pedir código de Jetson, Arduino o servo | Decirlo explícitamente; hoy está fuera de alcance |

## Si algo se atora
`docs` del kit en una página: https://github.com/JoahanMorales/upiixia-agentic-kit/blob/main/docs/HACKATHON.md (tabla «If something breaks»).
