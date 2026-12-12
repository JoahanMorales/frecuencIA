# Backlog published on claims (uak plan)

Append-only; added to .uak/TASKS.md from main. Why: adding tasks never waits for a PR.

## PU-030 · La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial (follow-up of PU-021)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-021
- **Follow-up of:** PU-021
- **Paths:** web/src/features/ficha/
- **Freeze-Allowed:** no
- **Acceptance:**
  - La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/ficha`
