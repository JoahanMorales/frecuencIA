# STATE

Phase: feature freeze; authorized fixes, rehearsal and submission only
Updated: 1797154744
AVAILABLE: PU-038 
CLAIMED: PU-033 PU-037 PU-042 
BLOCKED: PU-035 
REVIEW: PU-028 PU-031 PU-039 PU-040 PU-041 
INTEGRATED: (32; last 12) ... PU-021 PU-022 PU-023 PU-024 PU-025 PU-026 PU-027 PU-029 PU-030 PU-032 PU-034 PU-036 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
PU-028 | REVIEW | cris-devin | until 1797108307
PU-031 | REVIEW | devmoraless-2 | until 1797143067
PU-033 | CLAIMED | joahan-3 | until 1797155068
PU-035 | BLOCKED | joahan-1 | until 1797157444
PU-037 | CLAIMED | joahan-5 | until 1797157301
PU-039 | REVIEW | joahan-7 | until 1797168809
PU-040 | REVIEW | joahan-jetson | until 1797168959
PU-041 | REVIEW | joahan-jetson | until 1797168668
PU-042 | CLAIMED | joahan-jetson | until 1797157345

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1797153337 | allow | joahan | freeze exception: PU-035 PU-036 PU-037 PU-038 PU-039 | Why: mejora de camara e historial del dia
- 1797154041 | plan | joahan/joahan | tasks added: PU-040 PU-041 PU-042 | Why: backlog without PR (Plan-Channel: claims)
- 1797154601 | PU-037 | esquemas en app/services/formas.py (app/schemas tiene dueño); foto solo desde loopback y solo maquetas; almacen en datos/formas/<id>.json | Why: no tocar C
- 1797154609 | plan --amend | joahan/joahan | amended: PU-042 Paths: web/src/features/mesa/, web/src/features/mapa/PantallaMapa.tsx → web/src/features/mesa/; Verify changed; | Wh
- 1797154744 | PU-035 | no tocar pulso/tests/test_nodo.py; BLOCKED hasta que un humano añada camara a CAMPOS_DEL_CONTRATO | Why: prueba existente fuera de Paths

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
