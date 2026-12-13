# STATE

Phase: feature freeze; authorized fixes, rehearsal and submission only
Updated: 1797158099
AVAILABLE: PU-038 
CLAIMED: PU-033 PU-042 
BLOCKED: -
REVIEW: PU-028 PU-031 PU-037 PU-040 PU-041 
INTEGRATED: (34; last 12) ... PU-023 PU-024 PU-025 PU-026 PU-027 PU-029 PU-030 PU-032 PU-034 PU-035 PU-036 PU-039 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
PU-028 | REVIEW | cris-devin | until 1797108307
PU-031 | REVIEW | devmoraless-2 | until 1797143067
PU-033 | CLAIMED | joahan-3 | until 1797155068 (EXPIRED: release --expired --read-summary TOKEN)
PU-037 | REVIEW | joahan-5 | until 1797171888
PU-040 | REVIEW | joahan-jetson | until 1797172499
PU-041 | REVIEW | joahan-jetson | until 1797172490
PU-042 | CLAIMED | joahan-jetson | until 1797160782

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1797157461 | deadline lease/PU-037/1797157301 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797157461 | deadline lease/PU-042/1797157345 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797158082 | PU-042 | El panel lee /api/mesa (PU-041) con su propio cliente. No edita PantallaMapa ni App.tsx. Nivel de la mesa 1 a 10, nunca Richter. | Why: PantallaMapa estaba 
- 1797158090 | PU-041 | El servidor reenvia a MESA_URL con MESA_TOKEN en el encabezado X-Token; la clave no sale en ninguna respuesta. Sin mesa: disponible false y 503 con motivo. 
- 1797158099 | PU-040 | El grabador corre con el python3 del sistema (OpenCV de JetPack con GStreamer) y la medicion entra a pulso por --archivo. No toca pulso/. | Why: pulso/captu

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
