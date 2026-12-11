Date (UTC): 2026-12-11
Branch: feat/phase-5-code-a, reviewed at fffce9b
Independent reviewer R2, unedited

## Hallazgos

| # | Severidad | Archivo:línea | Qué pasa | Evidencia | Arreglo sugerido |
|---|---|---|---|---|---|
| 1 | media | src/report.py:609 (también :613, `effective_n_trials`) | Si una variante queda plana en todo el tramo fuera de muestra (OOS, out-of-sample), es decir con σ = 0, `build_search_report` se cae entero. Lanza `ValueError("sigma is 0: the Sharpe ratio is undefined")` al calcular V (a). En la selección esa variante ya era "no elegible", pero ni el diseño ni el código dicen qué hacer con ella en V (a) y en el N efectivo. `effective_n_trials` también fallaría, porque su correlación da NaN. Es el caso de la variante "B = siempre 0" de T5 llevada de punta a punta. | Script sintético (`edge.py` en el scratchpad): dos variantes, `sma20` y una que es SMA20 hasta 2018-12-29 y vale 0 desde 2018-12-30, con FOLDS3 y `gbm_bars(2)` → `1 FAIL: ValueError sigma is 0: the Sharpe ratio is undefined`. | Decidirlo y etiquetarlo como post-inspección. Hay dos salidas: (a) un `ValueError` explícito que nombre la variante y la sección 5.3.e, o (b) excluirla de V (a) y del N efectivo, decirlo en el reporte y conservar el contador. Más un test sintético del caso. |
| 2 | media | src/report.py:613 | En un reporte de búsqueda, `dsr["dsr"]` vale `dsr_b` y `dsr["sr0_daily"]` vale `sr0_b`. En el reporte de una variante, `dsr["dsr"]` es el único DSR (= `dsr_min`). Hoy el margen usa `dsr_min` y no hay error. Pero el mismo nombre significa cosas distintas según el tipo de reporte: si el código B (`verdict()`/`phase_label()`) o un notebook lee `dsr["dsr"]`, obtiene sin aviso el DSR con V (b), que puede ser mayor que el mínimo. Los notebooks 23 y 24 ya leen `dsr["sr0_daily"]`. | `grep` sobre src y notebooks: hoy nadie lee `["dsr"]["dsr"]`. En el caso sintético de 3 variantes (`md.py`) `dsr == dsr_min` solo porque V (b) > V (a); si V (a) > V (b), serían distintos. | Para una búsqueda: `"dsr": dsr_min` y `"sr0_daily"` = SR0 del mínimo, o quitar esas claves y dejar solo `dsr_a`/`dsr_b`/`dsr_min`. Un test que fije `d["dsr"] == d["dsr_min"]`. |
| 3 | media | tests/test_search.py:151-172; src/search.py:345-348 | T7 no protege el corte del backtest dentro de muestra (in-sample), solo el de `make_rule`. Hice mutaciones en copias del código y T7 y toda `test_search.py` siguen pasando (16 passed) con: `is_end = a` (la regla fija lee el open de a_k), `is_end = a - 1 día`, y `is_end = a - 2 días` en la variante reajustada (lee los 21 días de purga). T7 pasa con `is_end = a` solo por azar de la semilla: la SMA20 de `gbm_bars(5)` está plana el 2020-12-30 (señal 0), así que el open×10 de a_3 no entra en ningún retorno. | Mutaciones en el scratchpad: `isend_a`, `isend_a1` y `refit_isend_a2` → "16 passed". En cambio `nocut` y `cut_at_a` (sobre `purged_train_bars`) y `stitch_lookahead` sí fallan, como se espera. | Agregar a T7 una aserción directa sobre `sr.train[k]["last_read"]`: `< a_k − 1 día` para la fija y `< a_k − purge_days` para la reajustada. O usar en T7 una variante fija "siempre 1", así el ×10 desde a_3 cambia el Sharpe IS si alguien mueve el corte. |
| 4 | baja | docs/backtester.md:308 (§3.5); scripts/time_search_report.py | (a) La frase "most of it in the max-of-N sensitivity with N = 34 (run at costs × 1 and × 2)" choca con la propia tabla: 2 × 711.9 s = 1,424 s, más que el total DERIVED de 1,191.6 s. El punto 2 usa la exposición de SMA(20), con 300 trades, y el reporte usa la de la estrategia cosida, así que no son partes sumables. (b) En datos reales el tiempo puede ser muy distinto por tres razones. El costo de cada corrida depende de la rotación: en sintético medí 8.5 ms siempre comprado, 12.6 ms SMA80, 15.5 ms SMA20 y 19.8 ms SMA10. El máximo de N principal crece con variantes × 5 semillas: con 11 variantes (F8.1) serían unas 1.45 veces más corridas aleatorias. Y el script no mide variantes reajustadas, cuyo `make_rule` corre 2 veces por fold (expanding y rolling). La recta de dos puntos sí está etiquetada DERIVED; el intercepto negativo (−4.73 s) muestra ruido. | `tm.py` en el scratchpad (medianas de 30 llamadas a `run_positions` sobre `synthetic_bars()`). | Corregir o quitar la frase de "Reading". Decir que el tiempo escala con la rotación, con el número de variantes × semillas y con el costo de `make_rule`. Opcional: medir también una búsqueda con N = 34 variantes (D7 dice "N = 4 and N = 34" sin aclarar si N son variantes o el contador). |
| 5 | baja | src/search.py:282-288, :353 | No hay ninguna comprobación explícita de que las velas cubran la ventana OOS hasta `end`. Si terminan a mitad del último fold, el error sale por accidente desde `assert_causal`, con un mensaje engañoso ("check date … is the last candle"). | `short.py`: `gbm_bars(4)` cortado en 2021-06-30 con FOLDS3 → `ValueError: check date 2021-06-30 ... is the last candle`. | En `build_search_report`, si `bars.index[-1] < end_ts`, lanzar `ValueError` con un mensaje claro y la sección 4.1.c. |
| 6 | baja | src/report.py:47, :587 | El diseño A6 pide V_b con `sharpe_standard_error(r, "psr")`. El código importa la función privada `metrics._sharpe_se_from_moments`. Matemáticamente es lo mismo, porque `dsr_two_variances` recibe momentos y no la serie. Es la "solución más chica", pero no está etiquetada como post-inspección. | Lectura: `metrics.py:452` usa la misma fórmula con la misma SR = media/σ (ddof = 1). | Etiquetarlo en el docstring, o exponer un alias público en `metrics`. |
| 7 | baja | docs/evaluation-protocol.md:65, :477-479; experiments/phase-5-plan.md:31 (D7) | El protocolo 5.3.h todavía dice "`build_report(..., n_variants > 1)` raises `NotImplementedError` (`src/report.py:707`)", que ya no es cierto. El plan D7 dice "purge/embargo ≥ 21 days", pero el diseño A11 y el código no aplican embargo en el walk-forward. Es coherente (siempre se entrena antes de probar), pero el plan no lo dice. | Lectura. | No tocar el plan, que está sellado. Registrar en la ficha de F8.1 (§8) que el embargo de D7 se cumple de forma vacía en el walk-forward. Actualizar el texto de 5.3.h en la próxima revisión del protocolo (5.5). |
| 8 | baja | tests/test_search.py:261-280 | Los tests de T10 solo comprueban `ValueError`, sin `match=`. Un `ValueError` por otra causa (por ejemplo, el calentamiento) también los haría pasar. | Lectura. | Agregar `match=` con un fragmento de cada mensaje ("contiguous", "DEV_END", "at least 2", "unique", "exactly one", "label_horizon_days"). |

## Verificaciones que pasaron

- `pytest -q` completo en `feat/phase-5-code-a`: **593 passed** (33.7 s). Ningún valor esperado existente cambió.
- **El plan primero:** `git log main..feat/phase-5-code-a -- experiments/phase-5-plan.md` muestra solo `c2110b0`, que es el commit más antiguo de la rama. Ningún commit posterior lo modifica.
- **build_report de una variante igual que en main:** exporté `src` de main (`git archive`) y corrí el mismo `build_report` sintético en las dos ramas (GBM con semilla 3, SMA30, 2 semillas, `n_reps` 20). El Markdown es idéntico salvo dos líneas previstas por A13: "protocol v1.0" → "v1.1" y la línea "- protocol version: 1.1". `rep.search is None`.
- **Fugas (look-ahead):** `make_rule` solo recibe `purged_train_bars` en [lo_k, a_k − purge). Con un fold desde 2019, 2020 y 2021, la última fecha que recibe es 2018-12-10, 2019-12-10 y 2020-12-10. El backtest IS lee hasta a_k − 2 días en las fijas (2018-12-30…) y hasta a_k − 22 días en las reajustadas, igual en modo rolling. Las mutaciones que quitan o mueven el corte de la purga hacen fallar T6 y T7. Una mutación que mete look-ahead en el cosido (usar `sig[pos]`) hace fallar T8 y el test de ×2.
- **Cosido:** `target[d−1] = señal de la regla del fold k en d−1`, sin solapes entre folds, y una sola cuenta con `run_positions`. El bloque ×2 usa `target=main.target`, las mismas posiciones (está testeado). `fold_of` rechaza solapes y el reporte afirma que cada fila OOS cae en algún fold.
- **Unidades y fórmulas:**
  - V (a) es `np.var(ddof=1)` de Sharpes diarios (`sharpe` con periods = 1).
  - V (b) es el SE diario al cuadrado, con curtosis cruda (`moments["raw kurtosis"]`).
  - SR0 y DSR van en diario.
  - El N del DSR es `n_trials_after`, no el N efectivo.
  - El máximo de N principal usa N = número de variantes con todas las semillas; la sensibilidad usa N = contador con la semilla principal.
  - El margen "DSR vs threshold" usa `dsr_min`.
  - El texto dice "≤" cuando el contador es un piso.
  - La versión log recalcula las dos V; la descomposición en USDT sale con V (a) y con V (b).
- **Casos borde:**
  - Empates → la primera variante; NaN no es elegible; una fila toda NaN → `ValueError`.
  - Folds no contiguos o que pasan DEV_END → `ValueError`; el último fold que termina en 2025-12-01 queda cortado en DEV_END.
  - `train_start` dentro del calentamiento → `ValueError` ("first possible day 2017-06-21").
  - `purge_days=20` → `ValueError`; `21` con `label_horizon_days=30` → `ValueError`, también por `run_search`.
  - Una variante reajustada sin `label_horizon_days` → `ValueError`.
- **Markdown de una búsqueda** (caso sintético con SMA20, SMA40 y una reajustada): tiene la sección "Search (4.3.a, 5.3)", las tablas por fold (expanding y rolling 2 años), el optimismo de las dos, la tabla de variantes, V (a)/V (b), SR0, DSR, "DSR ≤ x" y "Effective N = 1.30 against the counter N = 25 (informative only; …)". En `not_applicable` ya no aparecen los 3 ítems.
- **Decisiones post-inspección:** (a) el fin del IS en a_k − 2 días es la lectura literal y es conservadora (pierde un día que sería causal). (b) Recalcular V (a) a costos ×2 en el bloque ×2 es coherente con 2.3.a. Las dos están documentadas.
- **Script de tiempos:** usa solo velas sintéticas, la recta de dos puntos está etiquetada DERIVED y no lee nada de `data/`.

## Valores HAND recalculados (con Python puro y `statistics.NormalDist`, sin funciones del repo)

- **T1:**
  - V_a = 0.00016666666666666666; sr0_a = 0.025783094180136988; dsr_a = 0.9368019252174336.
  - V_b = 0.0005011505752876438; sr0_b = 0.044708981535325924; dsr_b = 0.7527122766212075.
  - dsr_min = 0.7527… → "DSR ≤ 0.753". **Coinciden.**
- **T2:**
  - Idénticas: ρ = 1 → 1. Independientes: ρ = 0 → 4.
  - Intermedio: ρ = 0.5 exacto → 2.5 con la fórmula (i) ρ̄ + (1 − ρ̄)·N, y 2.2857142857142856 (16/7) con la (ii), (Σλ)²/Σλ².
  - El repo usa la (i) → 2.5. **Coincide.**
- **T3:** (1.2 + 1.0 + 1.4)/3 − 0.43 = 0.77. **Coincide.**
- **T6:** 2021-01-01 − 21 días = 2020-12-11 (excluido) → la última fecha es **2020-12-10**. **Coincide.**
- **T13:** media 2.5; desviación (ddof = 1) √(5/3) = 1.2909944487358056; (2.5 − 2.5)/σ = 0. **Coinciden.**

Scripts sintéticos usados, todos en `C:/Users/Ivan Alejandro/AppData/Local/Temp/claude/s/165117356818/scratchpad/`: `hand.py`, `single.py`, `edge.py`, `md.py`, `tm.py`, `short.py`, `chk.py`. Las copias mutadas del código están en las carpetas `mut_*`. No edité nada del repositorio.
