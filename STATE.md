# STATE

Phase: execution
Updated: 1797089929
AVAILABLE: PU-028 
CLAIMED: PU-024 PU-026 
BLOCKED: -
REVIEW: PU-027 PU-029 PU-030 
INTEGRATED: (24; last 12) ... PU-013 PU-014 PU-015 PU-016 PU-017 PU-018 PU-019 PU-020 PU-021 PU-022 PU-023 PU-025 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
PU-024 | CLAIMED | devmoraless-1 | until 1797092231
PU-026 | CLAIMED | saus-4 | until 1797092316
PU-027 | REVIEW | cris-2 | until 1797104028
PU-029 | REVIEW | saus-3 | until 1797103533
PU-030 | REVIEW | cris-devin | until 1797104298

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1797085401 | deadline lease/PU-020/1797085100 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797086450 | deadline lease/PU-013/1797086008 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797086696 | PU-022 | la medición del stream se decide en el render, no en el oyente | Why: el evento puede llegar antes de que se muestre el estado del nodo
- 1797089693 | PU-030 | follow-up of PU-021 by cris-devin: La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial | Why: same Paths, no
- 1797089898 | PU-030 | el renglon del historial envuelve la cifra en un span | Why: la prueba existente se_actualiza_sola busca la cifra exacta y ahora la da el historial; la comp

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
