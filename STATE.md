# STATE

Phase: feature freeze; authorized fixes, rehearsal and submission only
Updated: 1797157445
AVAILABLE: PU-038 
CLAIMED: PU-033 PU-037 PU-042 
BLOCKED: -
REVIEW: PU-028 PU-031 PU-040 PU-041 
INTEGRATED: (34; last 12) ... PU-023 PU-024 PU-025 PU-026 PU-027 PU-029 PU-030 PU-032 PU-034 PU-035 PU-036 PU-039 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
PU-028 | REVIEW | cris-devin | until 1797108307
PU-031 | REVIEW | devmoraless-2 | until 1797143067
PU-033 | CLAIMED | joahan-3 | until 1797155068 (EXPIRED: release --expired --read-summary TOKEN)
PU-037 | CLAIMED | joahan-5 | until 1797157301 (EXPIRED: release --expired --read-summary TOKEN)
PU-040 | REVIEW | joahan-jetson | until 1797168959
PU-041 | REVIEW | joahan-jetson | until 1797168668
PU-042 | CLAIMED | joahan-jetson | until 1797157345 (EXPIRED: release --expired --read-summary TOKEN)

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1797154609 | plan --amend | joahan/joahan | amended: PU-042 Paths: web/src/features/mesa/, web/src/features/mapa/PantallaMapa.tsx → web/src/features/mesa/; Verify changed; | Wh
- 1797154744 | PU-035 | no tocar pulso/tests/test_nodo.py; BLOCKED hasta que un humano añada camara a CAMPOS_DEL_CONTRATO | Why: prueba existente fuera de Paths
- 1797154856 | plan --amend | joahan/joahan | amended: PU-035 Paths: pulso/veredicto.py, pulso/medir.py, pulso/config.py, pulso/tests/test_veredicto.py, app/schemas/medicion.py, ap
- 1797154861 | allow | joahan | test change: PU-035 | Why: la lista de campos del contrato gana camara
- 1797155092 | deadline lease/PU-033/1797155068 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
