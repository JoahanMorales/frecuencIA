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

## PU-031 · Con un sismo abierto, el resultado de Tomar pulso no ofrece «Guardar como línea base» como botón primario (un clic por error borra la comparación en plena demo) (follow-up of PU-022)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-022
- **Follow-up of:** PU-022
- **Paths:** web/src/features/medicion/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Con un sismo abierto, el resultado de Tomar pulso no ofrece «Guardar como línea base» como botón primario (un clic por error borra la comparación en plena demo)
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/medicion`

## PU-032 · Centro de mando: vista 3D de la ciudad en morado (edificios reales extruidos, cámara inclinada, estilo de la referencia que pidió cris) con respaldo al mapa actual (follow-up of PU-020)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-020
- **Follow-up of:** PU-020
- **Paths:** web/src/features/mapa/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Centro de mando: vista 3D de la ciudad en morado (edificios reales extruidos, cámara inclinada, estilo de la referencia que pidió cris) con respaldo al mapa actual
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/mapa`

## PU-033 · Landing nueva: rondas de diseño con semilla y reconstrucción del landing (follow-up of PU-024)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-024
- **Follow-up of:** PU-024
- **Paths:** web/src/features/landing/, web/public/landing/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Landing nueva: rondas de diseño con semilla y reconstrucción del landing
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint`

## PU-034 · Rediseño de toda la app: tipografía, tamaños y componentes sobre la dirección nueva (follow-up of PU-009)

- **Type:** follow-up
- **Priority:** P1
- **Depends on:** PU-009
- **Follow-up of:** PU-009
- **Paths:** web/DESIGN.md, web/src/index.css, web/src/lib/ui/, web/src/App.tsx, web/public/design-lock/screens/, web/public/fuentes/
- **Freeze-Allowed:** no
- **Acceptance:**
  - Rediseño de toda la app: tipografía, tamaños y componentes sobre la dirección nueva
- **Verify:** `test -s web/DESIGN.md && ls web/public/design-lock/screens/*-1280.png && bash .uak/bin/uak lint && npm --prefix web run build`
