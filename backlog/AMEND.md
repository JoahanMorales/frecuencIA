# Amended tasks (uak plan --amend)

Append-only; the last section of an ID replaces its section in the backlog. Why: Paths can grow before review.

## PU-029 · El motor acepta torres con amortiguamiento alto (hasta 8 %) sin perder honestidad

- **Type:** bug
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3 · hallazgo de la revisión de PU-004: con amortiguamiento de 6 % se acepta 9 de 20 mediciones y con 7 % o más ninguna
- **Depends on:** PU-004
- **Related:** PU-010, PU-011, PU-026
- **Paths:** pulso/config.py, pulso/espectro.py, pulso/tests/test_amortiguamiento.py, pulso/tests/test_espectro.py
- **Freeze-Allowed:** yes
- **Acceptance:** Causa: el tramo del 80 % al 20 % del pico dura 0.22/ζ ciclos, así que exigir 4 ciclos útiles rechaza toda torre con ζ mayor de 5.5 %. Una torre de palitos con pegamento a medio curar puede amortiguar más, y entonces la demo en vivo rechazaría todas las mediciones., Cambio: el tramo de análisis pasa a ser del 90 % al 10 % del pico (0.35/ζ ciclos) y el mínimo de ciclos útiles por golpe pasa a 3, ambos como constantes con nombre en `pulso/config.py`. El tramo sigue siendo el mismo en la línea base y en las mediciones posteriores. Esta tarea sustituye en esos dos números a `IDEA.md` §5 pasos 4 y 6 (un humano actualizará el documento)., Con 20 semillas, 4.2 Hz, 5 golpes, ruido de 0.02 px: se aceptan al menos 19 de 20 mediciones con ζ de 0.02, 0.05, 0.06 y 0.08, todas con error ≤ 0.05 Hz, salvo que a ζ = 0.08 el error puede llegar a 0.08 Hz si la incertidumbre reportada lo cubre (error ≤ 2·incertidumbre)., No se relaja la honestidad: ruido blanco, caminata aleatoria y una senoide estable de cámara (1.3 Hz) siguen sin dar ninguna medición aceptada en 200 series por tipo, con y sin `f_base_hz=4.2`. El caso que la revisión encontró (2 de 200 senoides de 1.3 Hz dan una frecuencia falsa con `suficiente=True` y calidad menor de 0.5) queda cubierto: `estimar_f0` devuelve `suficiente=False` cuando la calidad es menor que `CALIDAD_MINIMA`., Las pruebas existentes de PU-004 siguen pasando. Solo se actualizan las 3 aserciones que fijan el tramo anterior (`pulso/tests/test_espectro.py`: CICLOS_MINIMOS == 4, duración del tramo ln(4)/(2πζf) y golpes con menos de CICLOS_MINIMOS ciclos a ζ 0.12) a los valores nuevos (3 ciclos, tramo 90 % a 10 %); ninguna otra aserción se toca. Autorizado por un humano con `uak allow PU-029 --tests`., La incertidumbre no puede salir menor al ensanchar el tramo de lo que la dispersión entre golpes justifica: una prueba compara la incertidumbre reportada con el error real sobre las 20 semillas.
- **Tests:** amortiguamiento_de_8_por_ciento_se_acepta_en_19_de_20, amortiguamiento_de_2_por_ciento_sigue_dando_error_menor_a_0_05, senoide_estable_de_camara_nunca_se_acepta, ruido_y_caminata_aleatoria_nunca_se_aceptan, la_incertidumbre_cubre_el_error_real
- **Verify:** `uv run --no-project --with numpy --with scipy --with opencv-python-headless --with pytest python -m pytest -q pulso/tests/`
- **Next step:** reproduce la tabla de la revisión con ζ = 0.06 y 0.08 antes de cambiar nada (scripts de referencia fuera del repo; escribe la prueba `amortiguamiento_de_8_por_ciento_se_acepta_en_19_de_20`)
## PU-042 · Panel «Mesa sísmica» en el centro de mando

- **Type:** feature
- **Priority:** P0
- **Estimate:** 1.5 h
- **Rubric / Spec:** C1, C2 · el sismo de la demo se lanza desde la misma pantalla donde se registra
- **Depends on:** PU-041
- **Related:** PU-034, PU-032
- **Paths:** web/src/features/mesa/
- **Reads:** web/src/lib/ui/, web/DESIGN.md, docs/mesa.md, web/src/features/mapa/PantallaMapa.tsx
- **Freeze-Allowed:** yes
- **Acceptance:** Recipe: flow · Un panel «Mesa sísmica»: intensidad, duración, iniciar, parar y el estado en vivo (conectada, temblando, quieta), leído de las rutas de la mesa del servidor., «Parar» siempre está a la vista mientras tiembla. Si la mesa no está disponible el panel lo dice con el motivo y no muestra controles muertos., La intensidad se rotula «nivel de la mesa, de 1 a 10»; no se llama Richter ni magnitud., El panel tiene su propio cliente dentro de su carpeta y se exporta listo para montarse junto a «Registrar sismo». La pantalla del mapa la tiene reservada PU-032: el montaje (una importación y una línea) va en una tarea de seguimiento cuando PU-032 se integre; esta tarea no edita la pantalla del mapa., `design-lint`, capturas en `.uak-shots/PU-042/` y `design-critic` SHIP. Las pruebas existentes del mapa siguen pasando sin cambiar sus aserciones.
- **Tests:** sin_mesa_el_panel_dice_no_disponible, iniciar_manda_intensidad_y_duracion, parar_esta_a_la_vista_mientras_tiembla, el_nivel_no_se_llama_richter
- **Verify:** `npm --prefix web run build && bash .uak/bin/design-lint && npx --prefix web vitest run --root web src/features/mesa`
- **Next step:** dibuja el panel con un doble del estado de la mesa antes de conectar la API
