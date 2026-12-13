# DECISIONS

Coordination decisions on the claims branch.
Why: a reversible option after 15 min keeps work moving.
- 1797064628 | PU-001 | oxlint en vez de eslint; uplot | Why: typescript-eslint no admite TS 7 de la plantilla; uplot pesa menos
- 1797065463 | PU-027 | Solo cifras de la lista Se puede decir en el pitch de HECHOS.md (0340658); costo y responsabilidad dichos como no definidos | Why: regla de honestidad ante gobierno
- 1797065604 | PU-010 | similitud con escala por mínimos cuadrados repesados (Huber) sobre todos los puntos de referencia | Why: lineal y robusta a puntos mal seguidos
- 1797065635 | PU-019 | cliente.ts hace su propio fetch para leer detail; los ganchos abren el stream solos | Why: api.ts descarta el cuerpo del error y esta fuera de Paths
- 1797067836 | PU-003 | R2 v1 | Why: primera en ambos jueces, 63.5/80
- 1797078752 | deadline lease/PU-010/1797068304 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797078752 | deadline lease/PU-019/1797068335 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797078752 | deadline lease/PU-027/1797068163 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797078752 | deadline decision/PU-003-1797067813/1797068713 | BLOCKED_OTHER_TASK | Option: R2 v1; Why: Sin humano presente (regla 5). R2 v1 (hija de R1/v7 sin fondo crema) fue primera en los dos jueces: agente 34/40, critico independiente 29.5/40, suma 63.5/80; siguen R2 v3 57, v4 55, v2 52.5. Ronda 1: v7 63.5, v6 54 (elegidas para criar), v3 54, v8 54, v2 51, v4 49, v1 48.5, v5 47. Criterios: proyector 1280x720, nombre tapado, centro de mando, cero generico. Costo real 1890k tokens en constructores (estimado 720k). Sin ronda 3: la ronda 2 no salio parecida. Detalle en .uak/design/rounds/R1/puntajes.md y R2/puntajes.md; no money, accounts, publishing or scope expansion.
- 1797078987 | allow | cris | test change: PU-029 | Why: El tramo 80-20 y 4 ciclos rechazan torres con amortiguamiento > 5.5 %; PU-029 actualiza solo esas 3 aserciones
- 1797078989 | plan --amend | cris/cris | amended: PU-029 Paths: pulso/config.py, pulso/espectro.py, pulso/tests/test_amortiguamiento.py → pulso/config.py, pulso/espectro.py, pulso/tests/test_amortiguamiento.py, pulso/tests/test_espectro.py; | Why: scope or criteria fixed before review
- 1797079305 | PU-019 | --no-red con motivo real | Why: el autor anterior no registro el rojo
- 1797080788 | PU-020 | probarTeselas inyectable para pruebas; contorno SVG por defecto si falla OSM | Why: la demo puede ir sin internet
- 1797081367 | deadline decision/PU-009-1797079966/1797080866 | BLOCKED_OTHER_TASK | Option: Direction R2 v1; Why: Elegida por PU-003 sin humano (63.5/80); lock con tokens AA, fuentes locales y 3 pantallas, design-critic SHIP b694a5e; no money, accounts, publishing or scope expansion.
- 1797082623 | PU-014 | en evento abierto cuenta evento_id asignado por el servidor | Why: el plan B envia mediciones grabadas con tomada_en anterior al evento
- 1797084185 | PU-015 | ids SSE por conexión desde Last-Event-ID+1 | Why: nunca repiten aunque el servidor se reinicie
- 1797085170 | PU-016 | orden calculado en informe.py con almacen+semaforo (no depende de PU-015); salida de Claude por herramienta con esquema Frases | Why: PU-015 aun no esta en main; tool_choice forzado da salida estructurada validable
- 1797085401 | deadline lease/PU-020/1797085100 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797086450 | deadline lease/PU-013/1797086008 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797086696 | PU-022 | la medición del stream se decide en el render, no en el oyente | Why: el evento puede llegar antes de que se muestre el estado del nodo
- 1797089693 | PU-030 | follow-up of PU-021 by cris-devin: La ficha compara contra la medicion que uso el semaforo (calculado_con), no la ultima del historial | Why: same Paths, no scope change
- 1797089898 | PU-030 | el renglon del historial envuelve la cifra en un span | Why: la prueba existente se_actualiza_sola busca la cifra exacta y ahora la da el historial; la comparacion cambia al llegar estado
- 1797090892 | PU-028 | sin skips: la prueba construye la web e instala Chromium si faltan | Why: done rechaza pytest.skip y el CI no trae Chromium
- 1797090907 | PU-031 | follow-up of PU-022 by cris-devin: Con un sismo abierto, el resultado de Tomar pulso no ofrece «Guardar como línea base» como botón primario (un clic por error borra la comparación en plena demo) | Why: same Paths, no scope change
- 1797091035 | PU-032 | follow-up of PU-020 by cris-devin: Centro de mando: vista 3D de la ciudad en morado (edificios reales extruidos, cámara inclinada, estilo de la referencia que pidió cris) con respaldo al mapa actual | Why: same Paths, no scope change
- 1797091146 | allow | cris | freeze exception: PU-032 | Why: mapa 3D morado pedido por cris
- 1797093888 | deadline lease/PU-032/1797093861 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797094619 | PU-032 | MapLibre 5.24.1 por CDN con SRI y teselas OpenFreeMap; respaldo a Leaflet | Why: pedido de cris: igual a la referencia sin importar internet; package.json es de PU-001
- 1797095168 | deadline lease/PU-031/1797094712 | REQUIRES_RECOVERY | Claim kept; read the summary and use release --expired --read-summary. No work is deleted.
- 1797095788 | deadline decision/PU-032-1797094594/1797095494 | REVERSIBLE_AND_LOG | Option: Mapa del centro de mando en 3D (MapLibre GL 5.24.1 desde unpkg con SRI + teselas vectoriales de OpenFreeMap), morado, con respaldo al mapa plano; Why: cris (humano del equipo) lo pidio en sesion con un video de referencia y dijo que no importa depender de internet; no se copio codigo de la referencia (sin licencia); sin dependencia en package.json porque es de PU-001 y su merge requiere humano; no money, accounts, publishing or scope expansion.
- 1797114255 | deadline freeze/event/1797096600 | FREEZE_DEMO_FIXES_ONLY | New claims only with Freeze-Allowed: yes; respect authorization.
- 1797152323 | PU-033 | follow-up of PU-024 by joahan-3: Landing nueva: rondas de diseño con semilla y reconstrucción del landing | Why: same Paths, no scope change
- 1797152355 | allow | joahan | freeze exception: PU-033 | Why: landing nueva despues del freeze
- 1797152482 | PU-034 | follow-up of PU-009 by joahan-3: Rediseño de toda la app: tipografía, tamaños y componentes sobre la dirección nueva | Why: same Paths, no scope change
- 1797152502 | allow | joahan | freeze exception: PU-034 | Why: rediseno de toda la app despues del freeze
- 1797153290 | PU-034 | Plex Serif+Sans; chips e insignias rectos; pestañas de texto; tokens --line-strong, --serie-2, --focus | Why: Bebas en mayúsculas y todo en 600 hacían ver la app como cartel; el dorado da 2.8:1 y no sirve de foco ni de serie
