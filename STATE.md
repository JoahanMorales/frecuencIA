# STATE

Phase: execution
Updated: 1797085409
AVAILABLE: PU-017 PU-018 PU-023 PU-024 PU-025 PU-026 PU-028 PU-029 
CLAIMED: PU-013 PU-020 PU-022 PU-027 
BLOCKED: -
REVIEW: PU-015 PU-016 PU-021 
INTEGRATED: PU-001 PU-002 PU-003 PU-004 PU-005 PU-006 PU-007 PU-008 PU-009 PU-010 PU-011 PU-012 PU-014 PU-019 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
PU-013 | CLAIMED | cris-devin | until 1797086008
PU-015 | REVIEW | devmoraless-1 | until 1797098585
PU-016 | REVIEW | saus-3 | until 1797099698
PU-020 | CLAIMED | cris-1 | until 1797085100 (EXPIRED: release --expired --read-summary TOKEN)
PU-021 | REVIEW | cris-2 | until 1797097528
PU-022 | CLAIMED | devmoraless-2 | until 1797087684
PU-027 | CLAIMED | joahan-2 | until 1797068163 (EXPIRED: release --expired --read-summary TOKEN)

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1797081367 | deadline decision/PU-009-1797079966/1797080866 | BLOCKED_OTHER_TASK | Option: Direction R2 v1; Why: Elegida por PU-003 sin humano (63.5/80); lock con tokens AA, fuen
- 1797082623 | PU-014 | en evento abierto cuenta evento_id asignado por el servidor | Why: el plan B envia mediciones grabadas con tomada_en anterior al evento
- 1797084185 | PU-015 | ids SSE por conexión desde Last-Event-ID+1 | Why: nunca repiten aunque el servidor se reinicie
- 1797085170 | PU-016 | orden calculado en informe.py con almacen+semaforo (no depende de PU-015); salida de Claude por herramienta con esquema Frases | Why: PU-015 aun no esta en 
- 1797085401 | deadline lease/PU-020/1797085100 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
