**Hallazgos: 1 alto, 4 medios, 7 bajos (12 en total).**

Lo revisé en `feat/phase-5-code-b` (3db1f30) contra `main`. Los tests pasan: 690 en total. Ninguna línea de test existente se borró ni se debilitó. El protocolo, el plan, las fichas y los notebooks no cambian en este PR. Los hashes coinciden: el del plan en HEAD es `1998308758d0…` y el de las decisiones es `6f1f1e6e…`. Lo que probé a mano lo corrí sobre una copia `git archive` en `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\600971693694\scratchpad\r3\` (ahí están `wt\`, `mut.py`, `hand.py`, `ub2.py` y `ks.py`), sin tocar la rama y solo con datos sintéticos.

| # | Sev. | Archivo:línea | Qué pasa | Evidencia | Arreglo propuesto |
|---|---|---|---|---|---|
| 1 | alto | `src/verdict.py:250-253` (`criteria_from_report`) | Cuando el contador es un piso (≥), el DSR es solo una cota superior (5.3.g). El reporte marca ese caso con `upper_bound_only` y escribe "the margin cannot show a firm pass". `criteria_from_report` ignora esa marca y le da al criterio (ii) un margen firme, así que `verdict()` puede dar "confirmed, firm". En la Fase 5 todos los contadores son pisos. | Regla sintética de prueba con mirada al futuro, solo para lograr un DSR alto (`ub2.py`): DSR 0.99966, `upper_bound_only=True`, y `verdict` devuelve **"confirmed, firm"**. La línea del mismo reporte dice "…upper bound: the margin cannot show a firm pass". | Si `upper_bound_only` es verdadero, que el criterio (ii) no pueda aportar un margen firme a "confirmed" (margen < 1 o un indicador explícito). Añadir un test. |
| 2 | medio | `src/verdict.py:108-127` con `:251` | `report.probability_margin` devuelve `inf` cuando el DSR vale exactamente 0 o 1, y `_check_criteria` rechaza márgenes no finitos. Resultado: `verdict(criteria_from_report(...))` se cae justo con un DSR saturado. | Con `ub.py`: DSR 1.0 → `ValueError: … margin_se must be a finite number ≥ 0, got inf`. | Aceptar `+inf` como margen válido (es ≥ 1 SE) o recortarlo, y añadir un test. |
| 3 | medio | `src/verdict.py:251-253` | 8.3.c dice que las sensibilidades son las de 8.3.a.1, y esa lista incluye "both V". En una búsqueda (V(a) y V(b) existen), el criterio (ii) solo tiene "log returns" y "costs x2". Si un DSR pasa y el otro falla, el código daría "refuted, firm (ii)" y el protocolo "at threshold". | Las claves `dsr_a` y `dsr_b` existen en `search_dsr_block` y no se usan. B7 copió la plantilla de una sola variante (fichas 23–24, "V(a) not applicable"). | Con `report.search` presente, añadir las sensibilidades "V (a)" y "V (b)" (`dsr_a ≥ thr`, `dsr_b ≥ thr`). |
| 4 | medio | `tests/test_verdict.py:357` | Los tests de `phase_label_inputs` con N_final mayor no prueban que de verdad se recalcule con N_final. | Mutaciones que sobreviven (59 passed): (a) no recalcular nunca; (b) recalcular el DSR con el contador del reporte; (c) recalcular `_pct_max_n` con el contador del reporte. El test solo pide `dsr ≤ dsr_report` y `0 ≤ pct ≤ 100`. | Exigir que el DSR baje estrictamente al pasar de N a N+6, y comparar el DSR con `rp.dsr_block(..., n_trials_after=n_final)`. Para el percentil, usar un fixture donde no salga 0. |
| 5 | medio | `tests/test_verdict.py:190` (fixture `small`) | `test_criteria_from_report_match_the_report` no distingue un cableado malo. En el fixture todas las sensibilidades salen False y todos los percentiles salen 0. | Valores del fixture: Sharpe −0.455, DSR 0.061 (log 0.031, ×2 0.034), percentiles 0.0 en todas las semillas y en ×2. La mutación "costs x2 de (ii) lee el bloque base" sobrevive. | Añadir un fixture con valores mezclados (una regla sintética cerca del umbral), o comprobar los valores numéricos fuente además de los booleanos. |
| 6 | bajo | `tests/test_kill_switch.py:41` | Ningún test distingue `≤` de `<` en el disparo: el caso HAND dispara en 699.30, no en 700 exacto. | La mutación `<=`→`<` sobrevive (7 passed). | Añadir un caso de frontera con tarifa 0 y patrimonio exactamente 0.70 × pico. |
| 7 | bajo | `src/report.py:1174` | El Markdown dice "no exit (triggered on the last row)" siempre que `exit_time` es None. Eso es falso cuando el disparo cae en una fila ya plana (decisión post‑inspección 4). Además, como "exit" puede salir una venta que la estrategia hacía de todos modos. | `ks.py`: disparo el 2024-01-03 con última fila 2024-01-06, y el texto dice "no exit (triggered on the last row)". En el caso A sale "exit 2024-01-04", pero esa venta es de la estrategia y el final es igual con y sin interruptor. | Distinguir los dos motivos en el texto y marcar si la salida la causó el interruptor (compararla con las ventas de `result_without`). |
| 8 | bajo | `docs/kill-switch.md:25` | "the switch cannot sell at a price it has not seen yet" confunde: vender en open[k+1] sería vender justo al precio que valoró la fila de disparo. La razón real es la convención del motor: se decide en close[t], y open[t+1] cuenta como información posterior. | Lectura de `backtest.py` (filas valoradas en la apertura siguiente; objetivo de t decidido en el cierre de t). | Reescribir esa frase y mencionar la alternativa de B15 (ver abajo). |
| 9 | bajo | `src/kill_switch.py:78` | La comprobación de causalidad usa `assert`, que desaparece con `python -O`. `docs/kill-switch.md:31` la presenta como una garantía. | Lectura del código. | Usar `if not …: raise AssertionError(...)`. |
| 10 | bajo | `src/verdict.py:169,177` y `tests/test_verdict.py:83-101` | Un criterio sin sensibilidades (`{}`) pasa la prueba de sensibilidades sin comprobar nada (post‑inspección 2). Con margen ≥ 1 SE puede dar "refuted, firm" aunque su ficha haya pre-registrado sensibilidades. Además, los casos de las fichas 23/24 omiten sensibilidades: 24 (i) vacía, (iii) sin log ni ×2; 23 (iii) sin ×2. No cambia el resultado. | Lectura del código y de los tests. | Pedir que `sensitivities={}` se declare explícitamente (un flag), o rechazarlo fuera de known‑answer. Completar los casos 23/24. |
| 11 | bajo | `src/verdict.py:198` | `_check_threshold` no comprueba nada si el reporte no guardó ese umbral. Ejemplo: un reporte de búsqueda sin `sharpe_threshold` acepta cualquier valor. | El test pasa `sharpe_threshold=0.0` a un reporte de búsqueda construido sin él. | Documentarlo, o exigir que el reporte tenga el umbral. |
| 12 | bajo | `src/features.py:91-92` | La segunda comprobación de holdout, después de redondear (post‑inspección 6), no tiene test. Un print a las 23:59:30+ pasa al día siguiente. | No hay ningún test con un print a las 2025‑11‑30 23:59:45. | Añadir ese test. |

**Reglas nuevas que no salen ni del protocolo ni del plan.** Todas están declaradas en B1–B18 o en las post‑inspecciones:
- None cuenta como cambio (B3, extendido desde las fichas 23–24).
- La regla de known‑answer (B4).
- ValueError ante NaN o entradas contradictorias en `phase_label` (B9).
- Se rechaza un N_final menor que el contador del reporte (B10).
- Empate de mejor año → el año más temprano; menos de 2 años → "not applicable"; σ = 0 → NaN (B11).
- Aviso para fechas de la serie que no son velas; nombre de columna no vacío (B12).
- Redondeo al minuto; NaN con menos de 3 prints; error ante una tasa NaN o un duplicado (B14).
- Retraso de dos días en la venta del interruptor (B15).
- Prueba de sensibilidades sin sensibilidades da verdadero (post‑inspección 2).
- `firm_by` es el primer criterio en orden.

Ninguna de estas reglas choca con el texto escrito, salvo la 1 (y en parte la 3), comentadas arriba.

## B4 / B8 / B15

**B4 (known‑answer, firmeza "not applicable").** Choca con una lectura literal de 8.3.c: si no hay margen ≥ 1 SE, el texto dice "Otherwise confirmed, at threshold". Esa lectura literal no tiene sentido para una reproducción con tolerancias absolutas, y el PR lo marca correctamente como *[owner]*, pendiente de v1.2. Hay una base más fiel para dos de las tres piezas:
- **Sin N5:** el protocolo ya lo dice. 4.3.b se aplica "for strategies (not benchmarks)" y §6 repite que "the minimum sample of 4.3.b does not apply to them". La ficha 22 reproduce el benchmark 1 (buy & hold) y el benchmark 2 (SMA(20)).
- **Sin "mixed":** 8.4.b compara "the strategy" con un benchmark, y la ficha 22 no prueba ninguna estrategia.
- **Sin firmeza:** esta parte es la única que es un hueco real. 8.3.a.2 mide márgenes en SE, y la ficha 22 no tiene criterios en SE.

Sugiero citar 4.3.b, §6 y 8.4.b en el docstring y dejar *[owner]* solo para la firmeza. Además, la propia ficha 22 usa "Confirms/Refutes" y "outcome 1", no "confirmed/refuted", y el test no lo menciona.

**B8 (ficha 24 → "refuted, firm").** La derivación es correcta.
- (ii) falla por 2.913 SE, el mismo número de la nota de 8.3.c y de la §7 de la ficha 24.
- (ii) sigue fallando con log returns: el notebook 24, celda 6 (base‑0), dice "DSR ≤ 0.041".
- (ii) sigue fallando con costes × 2: la misma celda dice "DSR ≤ 0.090".
- Las semillas y el bootstrap no afectan al DSR.
- (iii) también sería firme: 1.694 SE, percentiles entre 35.9 y 40.3, log 32.8, ×2 39.9.
- `firm_by="(ii)"` es correcto por el orden.

La ficha 23 queda "refuted, at threshold, mixed": los criterios que fallan, (ii) con 0.750 y (iii) con 0.024, están por debajo de 1 SE; las diferencias son +0.115 de Sharpe y −2,563.56 USDT. En el notebook 23 leí DSR ≤ 0.641 (log) y ≤ 0.747 (×2). La ficha 22 queda confirmada con firmeza not applicable.

Queda claro que esto es un caso de prueba y no una re-calificación: lo dicen los docstrings de los tres tests, B8, la cabecera del archivo de decisiones, el cuerpo del PR y `docs/backtester.md` §9.5. Ninguna ficha se toca en el diff. El único matiz es el hallazgo 10: los casos usan un subconjunto de las sensibilidades.

**B15 (venta en la apertura dos días después de la fila de disparo).** Es causal: la fila k se valora en open[k+1], y la primera decisión que puede usar ese dato es el objetivo con índice k+1, que se ejecuta en open[k+2]. La mutación "pico global" sí la detecta el test de causalidad. La comprobación interna (la curva sin cambios hasta k+1) es correcta.

Hay una regla más fiel a D9 ("→ off" en cuanto cae ≥ 30 %) y sin mirar el futuro: disparar sobre el patrimonio a precio de cierre, `cash_t + qty_t × close[t]` (descontando la comisión estimada de venta), que se conoce en close[t]. Con esa regla se pondría objetivo[t] = 0 y se vendería en open[t+1], igual que cualquier señal del motor: un día menos de exposición. El coste es que el valor del disparo usa close[t] y no la apertura siguiente con la que el motor valora su serie (en Binance 1d son casi iguales). La regla actual es aceptable y conservadora. Recomiendo que el dueño elija y que el documento explique bien el motivo (hallazgo 8).

## Valores HAND

Calculados por mi cuenta (`hand.py`, Python puro, otra implementación):

| Valor | Mío | Test |
|---|---|---|
| Rendimiento por año 2020/21/22 | 0.2100000000000002 / −0.05499999999999994 / 0.08000000000000007; mejor 2020 | 0.21 / −0.055 / 0.08; 2020 |
| Sharpe sin el mejor año | 1.6628744736604488 | 1.662874473660449 (diferencia < 1e‑15) |
| Sharpe con todos los días | 6.629835640238023 | 6.6298356402380225 |
| Interruptor: patrimonio por fila | 899.1008991008991, 799.2007992007993, 699.3006993006994, 599.4005994005995, 598.8011988011989, 598.8011988011989 | igual |
| Interruptor: disparo, pico, salida | disparo 2024‑01‑04; pico 1,000 (inicial); salida 2024‑01‑06 a 60 | igual |
| Interruptor: sin él | 649.3506493506494, 698.6013986013987 | igual |
| Percentil, caso A | NaN, NaN, NaN, 0, 100, 100, 33.333333333333336 | igual |
| Percentil, caso B | NaN, NaN, NaN, 100 | igual |
| Funding diario | 0.00025; 0.0005; NaN con `n_prints` 2 | igual |
| Fronteras de `phase_label` | base → indications; DSR 0.95 confirmed → pass; confirmed + mixed → nothing; 0.949 → indications; 0.80 → indications; 0.7999 → nothing; pct 90 → indications; 89.9 → nothing; ×2 = 0 → nothing; sin mejor año 0 o −0.1 → nothing; not run y N5 → not evaluable | igual (13 de 13) |

Mi primer intento del interruptor tenía una fila de más. Al ajustarlo a la convención "se descartan la primera y la última vela" coincide exactamente.

## Sin problemas

- **`verdict()`:** cumple 8.2 (N5 primero, luego la ficha, luego confirmed/refuted), 8.3.c (firmeza por criterio, "el mismo criterio", inconclusive sin firmeza), 8.4.b (mixed junto a cualquier resultado) y 4.3.b. Las mutaciones sobre "el mismo criterio" y sobre None las detectan los tests.
- **`phase_label()`:** respeta el orden exacto del plan, las desigualdades (≥ 0.95, ≥ 0.80, ≥ 90, > 0, > 0), el error para inconclusive que no es N5, la constante con la raya larga y el texto "DSR ≤ x (N = n)". No modifica el veredicto.
- **`daily_funding_signal`:** cumple D8 (el print de 00:00 de t+1 no entra en t; la mutación la detecta el test), el assert de {00, 08, 16} y la comprobación de holdout antes de todo.
- **`expanding_percentile`:** usa solo el pasado y "estrictamente menor"; reutiliza `past_only_percentile` correctamente. Las mutaciones "incluye t" y "rango sobre toda la muestra" las detectan los tests.
- **`join_non_candle`:** cumple 1.2.c (holdout antes de unir; quitarlo lo detecta el test), sin relleno (un `ffill` lo detecta el test), `assert_causal` con la columna, el mismo P&L con y sin ella, y el límite del closure documentado.
- **El interruptor:** dispara a 0.70 × pico con el pico desde 1,000, nunca re-entra (la mutación la detecta el test), dispara en las dos escalas de costes y no entra en el veredicto, el DSR ni la etiqueta.
- **`build_report` y `build_search_report`:** siguen sin dar veredicto y `report` no importa `verdict`. Las dos líneas nuevas salen en ambos bloques.
- **`phase_label_inputs`:** con el mismo N reproduce el percentil del reporte (misma ventana y la semilla `seeds[0]`) y rechaza un N menor.
- **Documentos:** las referencias de línea de `docs/backtester.md` (837, 963, 833–834) y los recuentos de tests (57/59/7/18) son correctos. §9 y §3.6 no prometen más de lo que hace el código.
- **Post‑inspecciones:** las 1, 3, 5, 7 y 8 están bien. La 2 y la 4 tienen matices (hallazgos 10 y 7). La 6 está bien pero sin test (hallazgo 12).
- **Seguridad:** no hay secretos ni datos en el diff, y el código está en inglés.

No apruebo ni rechazo el PR: solo informo.
