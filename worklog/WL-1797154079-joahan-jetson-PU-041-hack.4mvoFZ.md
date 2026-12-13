# worklog/WL-1797154079-joahan-jetson-PU-041-hack.4mvoFZ.md · PU-041

## Live summary
- Done: Rutas /api/mesa/estado, sismo, escenario y parar en c1ae7a7 (PR 37). 11 pruebas en app/tests/test_mesa.py y app/tests completo en verde. Probado en lectura contra la mesa real.
- Decision: El servidor reenvia a MESA_URL con MESA_TOKEN en el encabezado X-Token; la clave no sale en ninguna respuesta. Sin mesa: disponible false y 503 con motivo. No hay mesa simulada.
- Why: La clave se queda en el servidor y no hace falta CORS en la Jetson.
- Failing: Ninguna. Espera revisor desde hace mas de una hora.
- Commands: uv run pytest -q app/tests/test_mesa.py
- Next: Revisar y aprobar; el autor (joahan-jetson) se desconecta: tras la aprobacion cualquier agente corre uak merge PU-041. En la laptop de la demo: MESA_URL=http://<ip-tailscale-de-la-jetson>:5000 y MESA_TOKEN en .env.

## History
- 1797154079 | CLAIMED | joahan-jetson | claim; next: escribe `sin_mesa_configurada_dice_no_disponible` con un transporte falso de httpx | Harness: unknown | Model: unknown
- 1797154268 | REVIEW | joahan-jetson | done; PR https://github.com/JoahanMorales/frecuencIA/pull/37; evidence: c1ae7a7: bash .uak/bin/q uv run pytest -q app/tests/test_mesa.py -> OK exit=0, 11 pruebas; app/tests completo OK exit=0; ruff sin hallazgos; contra la mesa real GET /api/mesa/estado -> 200 disponible true, arduino_conectado true; POST parar sin clave -> 503 'La mesa rechazó la clave' · red at d59b522: E   AssertionError: assert [] == ['clave-de-pr...e-prueba-123']; reviewer: - | Harness: unknown | Model: unknown
- 1797158090 | REVIEW | joahan-jetson | checkpoint; next: Revisar y aprobar; el autor (joahan-jetson) se desconecta: tras la aprobacion cualquier agente corre uak merge PU-041. En la laptop de la demo: MESA_URL=http://<ip-tailscale-de-la-jetson>:5000 y MESA_TOKEN en .env. | Harness: unknown | Model: unknown
- 1797158429 | REVIEW | joahan-7 | review; reject; SHA c1ae7a752729a2c1e6bf584e028699a57782600f; reviewer joahan-7; cause security (checks green) | Harness: claude-code | Model: claude-fable-5-2
