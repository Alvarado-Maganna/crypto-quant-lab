# Revisión R1 · Fase 6 · M0 (plan + protocolo v1.2)

**Verificación de hashes** (sobre `origin/main` = `986d8d2`, después de `git fetch origin`) [M]:
- `experiments/phase-5-summary.md` → `502eed684fd713f920ac311fd8360e09d563bdb8ef5facb42cb46e01ec207fa3`: **coincide**.
- `docs/evaluation-protocol.md` → `989157e3cc9d171c0227923f9a76da1098b652e5bee8d5633b3eb6e40a5d076f`: **coincide**.

**Veredicto:** el plan **respeta** la decisión del dueño y C1–C3 en lo principal: el orden A (4h) → B (monedas) → C (pivote), 4h primero, 1h solo por conteo, fichas nuevas y contador que sube. Hay dos reinterpretaciones que hay que dejar escritas: C1 aplicado ficha por ficha (H5) y C2 limitado a la compuerta (b) (H5). **Todavía no está listo para fijarse.** Hay 4 hallazgos de severidad alta: la etiqueta de la fase no tiene una definición mecánica (H1), la compuerta (a) tiene casos borde que ya se conocen (H2), el "escrito antes" no es exacto (H3) y los benchmarks aleatorios no se pueden aplicar a 4h (H4). Además hay varias puertas abiertas a elegir algo después de ver datos (H6–H9).

Leyenda: [M] = medido (lo leí en el repo o en los materiales); [S] = supuesto.

---

## Hallazgos

### H1 · alta · MATERIAL 2 §1, §4 (ruta), D7; repo `experiments/phase-5-plan.md` D10, `src/verdict.py:326-395`
**Qué está mal.** La ruta depende de la etiqueta "indications/pass" frente a "nothing/not evaluable". El plan de Fase 6 no adopta ninguna definición de esa etiqueta [M].
- La definición existente es `phase_label()` del plan de Fase 5 (D10). Ese plan queda "out" (D9) [M].
- `phase_label()` usa `N_final` = contador "al final de la Fase 5, antes de las capas" [M].
- `phase_label()` solo acepta `run_status` ∈ {"run", "not run — N5 by design"}. Con cualquier otro valor lanza `ValueError` (`verdict.py:361-365`) [M]. Por eso no admite "not run — cost gate", "not run — data" ni las salidas de A2 [M].

**Por qué importa.** Sin fijar el N (¿el contador después de todas las fichas A que corren? ¿también las de A2? ¿también las de B?) y sin fijar los umbrales (DSR ≥ 0.80, percentil ≥ 90, etc.), la frase "indications → M8" no es mecánica. Un N elegido después de ver resultados cambia SR₀ y la etiqueta.

**Arreglo.** Agregar una decisión D13: "Labels = `phase_label()` with the rules and thresholds of phase-5-plan.md D10, unchanged; `N_final` = directional counter after every plan A card (4h and A2) that runs, before layers; for plan B, after every plan B card. Cards not run for (a), (c) or a failed condition are reported as 'not run — <reason>' and route as 'not evaluable'." Agregar también que M2 extiende `run_status` en el código, con tests.

### H2 · alta · MATERIAL 2 §4 (a), D1; repo `experiments/data-availability-audit.md:38,42`
**Qué está mal.** El cuaderno 20 ya midió los metadatos de 1h [M]:
- Binance spot BTCUSDT 1h **empieza el 2017-08-17 a las 04:00, no a las 00:00**.
- Tiene **28 huecos (128 horas)**; el peor va de 2018-02-08 01:00 a 2018-02-09 09:00.
- ETHUSDT 1h tiene el mismo perfil.

Si las velas 4h se arman con 1h, la primera vela 4h (00:00 del 2017-08-17) no existe [M]. Las velas nativas 4h probablemente tampoco [S]. Leída al pie de la letra, (a)(i) "no cubre toda la ventana" fallaría por ese detalle.

Tampoco están definidos [M]:
- la fuente de las 4h (klines nativos 4h o construidas desde 1h; D1 dice "if");
- qué pasa con una vela 4h a la que le faltan 1–3 horas (¿se arma o cuenta como faltante?);
- cómo trata (a)(v) el primer día, que viene incompleto, y los días con huecos.

**Por qué importa.** Estas decisiones definen si el plan A muere en el M1. Hoy se tomarían después de ver los datos.

**Arreglo.** Fijar ahora:
- la fuente: "native Binance spot 4h klines" o "built from 1h";
- que una vela 4h con alguna hora faltante cuenta como faltante;
- el texto de (i): "first bar on or before 2017-08-18 00:00 UTC and last bar open 2025-11-30 20:00";
- que (v) se mide solo sobre días completos.

### H3 · alta · MATERIAL 2 encabezado y §5; MATERIAL 3 bloques CHANGELOG y SECTION (intro)
**Qué está mal.**
- El plan dice "4h/1h/ETH not audited" y "committed before any 4h, 1h or ETH data is downloaded, audited or counted" [M].
- El cuaderno 20 ya consultó y midió los metadatos de 1h de BTC y ETH y de ETHUSDT 1d de Binance spot: inicio 2017-08-17, 0 huecos (`data-availability-audit.md:34,38,42`) [M].
- El catálogo dice "Binance spot 1d/1h since 2017-08-17, complete" (`docs/model-catalog.md:309`) [M].
- La compuerta (a) dice que (v) "does not apply to ETH, which has no audited 1d reference". Es falso: ETH 1d ya fue medido [M].

**Por qué importa.** El "escrito antes" es la base del pre-registro. Además, los umbrales de (a) (huecos > 3 días, 1 % faltante) se escribieron con los huecos de 1h ya a la vista; sin decirlo, la compuerta parece más independiente de lo que es.

**Arreglo.** Reemplazar el texto por: "before any 4h, 1h or ETH **prices or returns** were loaded for research; only metadata (first timestamps, gap counts) of BTC/ETH 1h and ETH 1d was seen in notebook 20 (data-availability-audit.md rows 34, 38, 42)". Corregir también la frase de ETH en (a).

### H4 · alta · MATERIAL 3 I6 (y P1); repo protocolo §6 benchmarks 3–4 (líneas 525-545)
**Qué está mal.**
- I6 dice que los benchmarks corren "on 1d bars exactly as in v1.1" [M].
- Los benchmarks 3 y 4 barajan **los tramos de exposición de la propia estrategia** [M]. Una exposición en 4h (tramos de 2 o 3 velas, cambios a las 04:00, etc.) no se puede representar en velas 1d [S].
- El benchmark 4 alimenta `pct_max_N`, que decide "indications" [M].
- Para un experimento con monedas juntas no se dice cuál es el buy & hold: ¿BTC solo, o 50/50 sin rebalanceo? [M]

**Por qué importa.** O el benchmark no se puede implementar, o se implementa con una regla decidida en el M2, después del plan.

**Arreglo.** I6 debería decir: "Benchmarks 1–2 on 1d bars; benchmarks 3–4 shuffle the strategy's own spells on its own bar size, then compound to daily returns (I3). Pooled: buy & hold = the same sleeves held from start to end (50/50, no rebalancing)."

### H5 · media · MATERIAL 2 §4 (ruta) y D1 frente a `phase-5-summary.md` C1/C2 (líneas 55-56)
**Qué está mal.**
- C1 dice: "Option 2 ends and option 1 starts if **any** of these happens… (d) a model is run and labelled 'nothing'" [M]. El plan aplica las compuertas **por ficha**: si una ficha sale "indications" y otra "nothing", la fase cierra en M8 [M]. Al pie de la letra, C1 abriría el plan B.
- C2 dice "1h only if 4h fails". D1 lo limita a fallar (b) [M].

Las dos son reinterpretaciones razonables. El MATERIAL 1 dice que el dueño las fijó (D1 detalle, D12) [M], pero el plan no las nombra como reinterpretaciones.

**Por qué importa.** Un R8 o el propio dueño podría leer C1 al revés al cierre.

**Arreglo.** En §2 agregar: "C1 is applied per card (as phase-5-plan D5); option 2 ends when no plan A card is labelled 'indications' or 'pass'. C2 is narrowed to gate (b): fixed by the owner on 2026-12-11."

### H6 · media · MATERIAL 2 §4 (b)/(c) para F8.1-4h; repo `experiments/26_f81_regression.md:151-153, 251-253`
**Qué está mal.**
- F8.1 no tiene preflight ajustado. En la Fase 5 los round trips se estimaron con una tasa de cambio **ASUMIDA de 0.25** [M].
- Hoy ya se conoce la tasa realizada a 1d, **≈ 0.14** (R5, hallazgo 11) [M].
- El plan no fija cómo se estiman los round trips de F8.1-4h para (b) y (c) [M].

**Por qué importa.** La tasa supuesta decide las dos compuertas. Elegirla ahora con el 0.14 a la vista, o en el M3, es snooping. Además, una cota superior infla el costo estimado en (c).

**Arreglo.** Agregar en D3.1: "F8.1-4h preflight = number of decision points in the OOS window × 0.25 (ASSUMED, the card 26 value) / 2, for both (b) and (c); the measured 1d rate is not used."

### H7 · media · MATERIAL 2 D7; repo `phase-5-plan.md` D6, `trial-counter.md` fila F8.1 (+11)
**Qué está mal.** D7 dice "every run card adds its variants" [M]. En la Fase 5, los benchmarks B1–B5 de F8.1 (que se reajustan en cada fold) sumaron +1 cada uno [M]. El plan no dice si F8.1-4h vuelve a sumar sus 5 benchmarks [M].

**Por qué importa.** Si no se cuentan, N y SR₀ quedan más bajos de lo honesto. Es una puerta trasera.

**Arreglo.** Escribir: "F8.1 cards also add +1 per refitted benchmark (B1–B5), as phase-5-plan D6."

### H8 · media · MATERIAL 2 D10/D11 (plan B)
**Qué está mal.** D11 fija los modelos (F6.2, F8.1, F4.3 a 1d), pero no sus variantes ni sus valores [M]. Las fichas B se escriben después de ver cómo terminó el plan A [M]. Tampoco está fijado:
- si F6.2 en ETH lee el funding de ETH (desde 2019-11-27) o el de BTC [M: fecha en audit:47];
- si F8.1 se ajusta por moneda o sobre los datos de las dos monedas apilados [M];
- que la pata BTC de F8.1 a 1d repite posiciones ya vistas en la ficha 26 [M].

**Por qué importa.** Cada una de esas elecciones puede hacerse mirando el resultado del plan A.

**Arreglo.** Agregar en D11: "Plan B variants = exactly those of cards 25–27 (same values); F6.2 reads each coin's own Binance funding; F8.1 is fitted per coin with the card 26 settings; the BTC sleeve repeats seen 1d positions (disclosed, counted as new trials)."

### H9 · media · MATERIAL 3 P3 y CHANGELOG; repo protocolo 5.2.e (d) (líneas 444-446)
**Qué está mal.**
- P3 dice que un experimento con monedas juntas usa "the highest counter among its coins". No dice **a qué contadores se suman** sus trials, ni cuál es el contador direccional de ETH antes del plan B [M].
- Las reglas P1–P4 sirven exactamente al caso del carry (el catálogo proponía juntar BTC+ETH, ≈ 34 round trips), y se escriben después de ver su preflight (20/18). Aun así, el +1 de la v1.2 no toca el contador del carry [M].

**Por qué importa.** Si solo se suma a BTC, un experimento futuro solo con ETH empezaría con un contador bajo aunque ETH ya se haya usado.

**Arreglo.**
- P3: "Its trials are added once per variant to the counter of every coin in the pool; ETH directional counter before plan B = ≥ 1 (floor)."
- Además, una de dos: "P1–P4 apply to directional experiments only; pooling a carry needs a later version", o +1 también al carry.

### H10 · media · MATERIAL 3 intro de SECTION y CHANGELOG; repo protocolo líneas 81 y 90
**Qué está mal.**
1. El alcance del protocolo dice "every strategy experiment of **Phases 4 and 5**" (l. 81) y "Scope of v1.1" (l. 90). Ningún POINTER ni el bloque VERSION lo tocan, así que la Fase 6 queda formalmente fuera [M].
2. "For 1d single-coin experiments nothing in sections 1–10 changes" choca con X1 (cambia 5.3.h para todos), X2, X3, I10 e I11, que son generales [M]. Así redactado, el kill switch y los arreglos de texto solo regirían para 4h o monedas juntas.
3. Las secciones del protocolo son 0–11, no 1–10 [M].

**Arreglo.** Cambiar la l. 81 a "Phases 4–6" y la l. 90 a "Scope of v1.2". En la intro: "Sections 0–11 are unchanged for 1d single-coin experiments, except N.3 (I11), N.4 (X2, X3), I10 and X1, which apply to every experiment."

### H11 · media · MATERIAL 3 (identificadores); repo protocolo changelog líneas 60-68
**Qué está mal.**
- La tabla de cambios de la v1.1 ya usa los ids **P1** (commit previo a la corrida), **P2** (sellos `now_utc`) y **X1** (redacción del alcance) [M]. La v1.2 reutiliza P1–P4 (monedas) y X1–X3 con otro significado [M]. MATERIAL 2 D11 cita "protocol P2" [M].
- I9 no existe (salta de I8 a I10) [M].

**Por qué importa.** "Protocolo P2" pasa a tener dos sentidos, y un principiante no sabe cuál es.

**Arreglo.** Renombrar a PC1–PC4 y TX1–TX3 (o usar un prefijo "v1.2-"), y añadir: "(I9 intentionally unused)", o renumerar.

### H12 · media · MATERIAL 3 bloques X1 y CHANGELOG; repo protocolo líneas 41-69 y 65
**Qué está mal.**
- La línea 65 es la fila **R1 del historial de la v1.1**, en la celda "Why". Reemplazarla reescribe lo que era cierto en la v1.1 [M].
- El texto nuevo de X1 coincide exactamente con `src/report.py:833-834` [M]. En cambio, la cita `report.py:707` del texto actual ya apunta a `_evaluate` [M].
- El bloque CHANGELOG manda poner el texto "in the description cell" con id V2, pero la tabla tiene 5 columnas (# · Section · Change · Why · Source) y se titula "Changes from v1.0" [M]. Quedan sin definir las celdas Section, Why y Source, el título y el índice (Contents, l. 24-37).

**Arreglo.** No tocar la l. 65. Aplicar X1 solo en 5.3.h, con fila V2 = Section: "0, 5.3.h, 5.5, new §12"; Why: "Phase 6 needs intraday and pooling rules"; Source: "experiments/phase-6-plan.md". Renombrar el encabezado a "Changes from v1.0 and v1.1" y añadir §12 a Contents.

### H13 · media · MATERIAL 2 §4 orden de (b) → (c); ruta "Cards failing (b) only → A2"
**Qué está mal.** La ruta aplica (b) y después (c) [M]. Para saber si una ficha falló "(b) only" hay que haber calculado también (c). Si (b) falla primero y (c) no se calcula, no se sabe si la ficha va a A2 o queda fuera [M].

**Arreglo.** Escribir: "The preflight always computes both (b) and (c) for every variant; a card goes to A2 only if it fails (b) and passes (c)."

### H14 · media · MATERIAL 3 I11; repo `docs/kill-switch.md` §2.1 (l. 44-47) y §3
**Qué está mal.**
- `kill-switch.md` deja pendiente: "For the owner, in Phase 6: choose the real rule (B15 or the close-price trigger) before a kill switch protects real money" [M].
- I11 fija la venta "two calendar days after the trigger day" (B15) para papel y operación, y a la vez dice que `kill-switch.md` "stays the source for its details" [M].
- El umbral del 30 % está ligado a "1x, 100 % del capital", y el tamaño real se decide en una fase posterior (§3) [M].

**Por qué importa.** Esa elección del dueño queda tomada sin que él la haya hecho.

**Arreglo.** I11 debería decir: "…mandatory for paper/live; the trigger rule (B15 or close-price, docs/kill-switch.md §2.1) and the threshold are chosen by the owner before paper trading; for any bar size it is evaluated in calendar time (once a day at 00:00 UTC)."

### H15 · baja · MATERIAL 3 I2
**Qué está mal.** "Belongs to development iff it **closes before** 2025-12-01 00:00", pero la vela 4h que abre el 2025-11-30 a las 20:00 cierra exactamente **a** las 00:00, y el mismo texto la llama "last 4h bar" [M]. El guard de código sí es coherente: `require_dev` rechaza ≥ `SEEN_START` sobre la hora de apertura (`validation.py:62`) [M].

**Arreglo.** "…if and only if it closes **at or before** 2025-12-01 00:00 UTC (open time + bar length)."

### H16 · baja · MATERIAL 3 P2
**Qué está mal.** No define si los intervalos son abiertos o cerrados. Un ETH que entra en la misma apertura en que BTC sale, ¿se solapa? [M] "Same direction" no aplica en long/flat, pero no estorba [M]. Con más de 2 monedas el orden está definido [M].

**Arreglo.** "Holding interval = [entry open, exit open), half-open; touching endpoints do not overlap; the forced exit counts."

### H17 · baja · MATERIAL 3 POINTER (lugares que faltan)
**Qué está mal.** Los 7 lugares indicados existen y caben [M]. Hay otros que hablan de "día" y no tienen POINTER:
- 2.1.e (cierre del día t → apertura de t+1: la regla anti-look-ahead);
- 1.2.c ("aligned to the daily index", que choca con I7);
- §6 (benchmark 3);
- 4.2.b (el embargo, en días o en velas, que I5 no lista; además `validation.purged_kfold_detail` cuenta posiciones, l. 118-149).

En 4.3.b, el punto de inserción (l. 384-385) parte el bullet antes de su "Why" [M]. La sección 11 (checklist) no agrega ítems de la v1.2 [M].

**Arreglo.** Añadir el POINTER en 2.1.e, 1.2.c, §6 y 4.2.b. Agregar a I5: "embargo (if any) in days". Añadir 2 ítems al checklist: retornos diarios (I3) y round trips efectivos (P2).

### H18 · baja · MATERIAL 2 (todo) y MATERIAL 3 I10
**Qué está mal.** El plan nunca dice "Binance" (solo "4h BTCUSDT spot") [M]. I10 define dataset = "asset + market type + development period" y **quita el exchange**, que sí está en la definición de 5.2 y en `trial-counter.md:6` [M]. CLAUDE.md pide atar cada precio a un exchange.

**Arreglo.** Usar "Binance spot BTCUSDT / ETHUSDT" en D2 y (a). En I10: "a dataset is exchange + asset + market type + block".

### H19 · baja · MATERIAL 2 D5 (referencia DERIVED)
**Qué está mal.** El umbral es "simple, uncompounded" (25 % = 62.5 × 0.40 %), pero la referencia "≈ 222 USDT/año, ≈ +28.5 %" está **compuesta** (1 − 0.004)^62.5 [M; aritmética verificada]. Tampoco está escrita la fórmula de "round trips por año" [M].

**Arreglo.** "Annual cost = estimated round trips / (OOS calendar days / 365) × 0.40 %, unrounded" y "(reference compounded: (1 − 0.004)^62.5 …)".

### H20 · baja · MATERIAL 2 D3 (capas), D2 y ruta M4
**Qué está mal.**
- Las capas F7.3/F7.2 a 4h no tienen lugar en la ruta (¿antes o después de M8?) y no se dice si "MA200" pasa a ser 200 velas [M].
- No se dice si las fichas 1h que sobreviven en A2 corren en M4 [M].
- F6.2 a 1d tuvo OOS desde 2021-01-01 (trial-counter) y D2 dice "first test year 2020" para todas: no está dicho cuál rige para F6.2-4h [M].

**Arreglo.** Escribir una línea por cada punto: "layers: same numbers in bars, run after M4 and before M8, only if a card is 'pass'"; "A2 survivors run in M4"; "F6.2-4h OOS starts 2020-01-01 (D2)".

### H21 · baja · MATERIAL 2 D3.1
**Qué está mal.**
- La conversión "mismos números en velas" tiene dos excepciones elegidas a mano, aunque antes de ver datos [M]:
  - F8.1 a 1d decide **por calendario** (`day_of_week == 6`, `f81_ridge.py:35,139`), no "cada 7 filas";
  - F6.2 usa 3 prints (24 h) en vez de "3 velas".
- "Every 7 bars" se descuadra si falta una vela [S]. No dice si se decide al **cierre** de la vela que abre el domingo a las 00:00 [M].

**Arreglo.** Marcarlas *[post-inspection]* o "owner choice". Escribir: "decision at the close of the bar opening Sunday 00:00 UTC and every 28 h after it by timestamp, re-anchored each Sunday."

### H22 · baja · Varios (claridad)
- **VERSION:** cambiar solo el token borra la fecha de la v1.1. Mejor: "**Version 1.2 — 2026-12-11** (version 1.1: 2026-12-10; 1.0: 2026-12-06)". Falta la etiqueta "[v1.2]" en la leyenda (l. 17-19) [M].
- **X3:** "when the DSR does not pass, written 'DSR ≤ x'" puede leerse como si al pasar no se escribiera así. 5.3.g y el plan de Fase 5 (D10) piden siempre "DSR ≤ x" [M]. El código coincide con X3 (`report.py:798`) [M].
- **Inglés:** "entrar poco a poco" en §1 del plan está en español. El repo usa "enter gradually" [M].
- **M2:** el plan omite "decide jupyter/nbconvert in requirements.txt" del temario, y CLAUDE.md exige confirmar los paquetes nuevos con el dueño [M].
- **Nombre de fase:** `docs/decisions/exchange-and-instruments.md` dice "Next review: Start of Phase 6 (Production)". Ahora la Fase 6 es de investigación: conviene una nota de una línea [M].
- **Tests:** la cifra "Tests at commit: 819" no la verifiqué, porque no corrí tests [S].

---

## Respuestas puntuales

- **E · I3:** se puede implementar, pero no con el motor actual. `backtest._check_bars` exige velas a las 00:00 UTC (`backtest.py:132`) y `daily_returns` usa `result.daily` [M]. El M2 tiene que valorar el equity a las 00:00 UTC (como la tabla diaria actual, que valora en la apertura siguiente) y componer. Conviene escribir ese punto de valoración en I3 [S].
- **E · I5:** es coherente con `search.check_purge` (en días, ≥ 21 y ≥ horizonte; `search.py:138-147`) [M]. Con `f81_label`, que desplaza filas (h = 30 → 30 velas, `f81_ridge.py:90-99`), el horizonte en días es ceil(31 × 4 / 24) si se cuenta desde la apertura t+1. Con la purga de 21 días no hay conflicto [M/S].
- **F · Contador:** ≥ 32 → ≥ 33 es correcto. Coincide con `trial-counter.md` (último valor direccional ≥ 32) y con el precedente de la v1.1 (+1 solo direccional, l. 15) [M]. I10 no baja ningún contador: junta todas las velas de BTCUSDT spot en uno, lo que es conservador [M]. Matices en H9 (carry y ETH) y H18 (exchange).
- **C · Empates:** 25 % exacto pasa y 30 exacto pasa ("< 30" falla); los dos están bien definidos [M]. Si una ficha falla (b) a 4h y otra pasa, el plan ya lo resuelve por ficha [M]. ETH empieza el 2017-08-17, igual que BTC (audit:34), así que el período común no recorta nada [M].

---

## Tabla resumen

| id | severidad | arreglo (≈ 10 palabras) |
|---|---|---|
| H1 | alta | Adoptar `phase_label` de la Fase 5, definir N_final y run_status nuevos |
| H2 | alta | Fijar fuente 4h, vela incompleta, inicio 04:00 y días completos |
| H3 | alta | Declarar los metadatos 1h/ETH ya vistos en el cuaderno 20 |
| H4 | alta | Benchmarks 3–4 sobre las velas propias; buy & hold de monedas juntas |
| H5 | media | Escribir C1 por ficha y C2 limitado a (b) |
| H6 | media | Proxy de F8.1-4h con tasa 0.25 fija, no 0.14 |
| H7 | media | Benchmarks B1–B5 de F8.1 suman +1 cada uno |
| H8 | media | Fijar variantes, funding por moneda y ajuste de F8.1 en B |
| H9 | media | Trials a todos los contadores; ETH ≥ 1; carry excluido o +1 |
| H10 | media | Alcance "Phases 4–6"; reglas generales fuera de "nada cambia" |
| H11 | media | Renombrar P1–P4/X1–X3; aclarar el hueco de I9 |
| H12 | media | No reescribir la línea 65; completar celdas e índice |
| H13 | media | Preflight calcula siempre (b) y (c) antes de rutear |
| H14 | media | I11 no fija B15; el dueño elige antes de papel |
| H15 | baja | I2: "closes at or before" 2025-12-01 00:00 |
| H16 | baja | P2: intervalos semiabiertos; tocar no es traslape |
| H17 | baja | POINTER en 2.1.e, 1.2.c, §6, 4.2.b; checklist |
| H18 | baja | Nombrar Binance; I10 incluye el exchange |
| H19 | baja | Fórmula de costo anual; marcar la referencia como compuesta |
| H20 | baja | Ubicar capas, corridas de A2 e inicio OOS de F6.2 |
| H21 | baja | Marcar excepciones de conversión; anclar la decisión de F8.1 |
| H22 | baja | Formato de VERSION, X3, inglés, requirements, nombre de fase |

Archivos relevantes (leídos con `git show origin/main:<ruta>`):
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\docs\evaluation-protocol.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\phase-5-summary.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\phase-5-plan.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\trial-counter.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\data-availability-audit.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\26_f81_regression.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\cards-decisions-f5.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\docs\kill-switch.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\docs\model-catalog.md`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\verdict.py`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\report.py`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\search.py`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\f81_ridge.py`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\validation.py`
- `c:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\src\backtest.py`
