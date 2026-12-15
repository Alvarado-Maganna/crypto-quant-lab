## Veredicto (3 líneas)
1. Probé el cálculo en sí (saldo diario, √365, n_obs, DSR, bootstrap, N5, benchmarks, walk-forward con reajuste e interruptor) con pruebas propias, sin usar los ayudantes de los tests. No encontré ningún error que cambie un número sin avisar [MEDIDO].
2. Sí se puede usar para sellar las fichas 31 y 33. Antes de sellar la 32 (F8.1-4h) hay que adaptar la ruta F8.1 (H3). Antes de correr notebooks largos (M4, sobre todo 1h) hay que arreglar `scripts/run_notebook.py` (H1).
3. No encontré nada de gravedad alta. Hay 3 hallazgos de gravedad media y 4 de gravedad baja. Ninguno contradice C1–C20, el plan ni el protocolo.

## Hallazgos

**H1 — media — `scripts/run_notebook.py:111, 145, 186-197`**
- **Qué está mal:** el límite de espera es por mensaje (`get_iopub_msg(timeout=3600)`), no por celda. Si se agota, salta `queue.Empty` y nadie la captura. Aun así, el `finally` guarda el archivo, porque `ran` es True. Resultado: las celdas ya corridas quedan con salidas nuevas y las celdas no corridas conservan las salidas viejas de la corrida anterior, sin ninguna marca de error. Lo mismo pasa con un error en una celda (por el `break`) y con Ctrl+C.
- **Ejemplo [MEDIDO]:** con un kernel falso y 4 celdas con salidas viejas, cuando la celda 2 agota el tiempo el archivo queda así:
  - celdas 0 y 1: «NEW output», con números de ejecución 1 y 2;
  - celdas 2 y 3: «OLD output», con números de ejecución 102 y 103.
- **Por qué es realista [MEDIDO]:** una corrida al azar de 4h sobre 10.949 velas tarda 0,034 s. Un informe pide decenas de miles de corridas (33 × 1.000 = 0,3 h solo para la sensibilidad), y en 1h cada corrida tarda unas 4 veces más. Una celda que trabaja más de 1 h sin imprimir nada es posible.
- **Riesgo:** al volver a correr un notebook, la etiqueta vieja puede quedar guardada al lado de números nuevos.
- **Regla:** C20 y el paso 2 del ciclo de notebooks («corrida limpia de arriba abajo»).
- **Arreglo mínimo:** vaciar `outputs` y `execution_count` de todas las celdas de código antes de correr. Capturar `queue.Empty` y `KeyboardInterrupt`, y guardar en la celda una salida de error que la nombre. Opcional: un tope por celda medido con reloj real.

**H2 — media — `src/features.py:70-88` (`join_non_candle` intradía)**
- **Qué está mal:** la función exige que exista un timestamp por vela dentro del tramo de la serie, pero acepta valores NaN sin contarlos. También acepta, sin avisar, velas antes del primer timestamp o después del último, que quedan en NaN.
- **Si una regla lee NaN como 0:** el motor no se entera. Solo se queja si la posición misma es NaN (`backtest.py:299`), y aun entonces el mensaje es engañoso («the warm-up is not over»).
- **Ejemplo [MEDIDO]:**
  - Faltan 2 pagos de funding (2021-01-10, 00:00 y 08:00): salen 8 velas de 4h con NaN, la unión las acepta, y una regla `(funding < c).astype(float)` corre sin ningún aviso y queda plana en esas velas.
  - Una serie que termina antes que las velas deja 87 velas en NaN y también se acepta.
  - `f62_signal` trata el NaN como «no hay disparo», y eso es lo que dice la ficha [LEÍDO].
- **Regla:** C12 («NaN. No filling»). Convertir NaN en 0 equivale, en la práctica, a rellenar.
- **Arreglo mínimo:** que `join_non_candle` devuelva o avise cuántos NaN hay dentro de [start, end], y que el informe o la ficha los registre. No hace falta cambiar C12.

**H3 — media — `src/f81_ridge.py:282` y `:136`**
- **`benchmark_oos`:** llama a `search.run_search` sin `bar_size`. Con velas de 4h, eso termina en `assert_causal(..., "1d")`, que da error [LEÍDO]. Es un error que se ve, no uno silencioso, pero el plan D7 exige los benchmarks B1–B5 reajustados para la ficha 32.
- **`weekly_signal`:** decide con `day_of_week == 6`. Si se reutiliza en 4h, decidiría en las 6 velas del domingo en lugar de seguir la cadencia de 28 h de C11. Este error sí sería silencioso [LEÍDO].
- **Regla:** D3.1 y C11.
- **Arreglo mínimo (en M3, antes de sellar la 32):** pasar `bar_size` en `benchmark_oos`, y en 4h usar `intraday.signal_at_decision_points` en lugar de `weekly_signal`.

**H4 — baja — `src/search.py:76, 331`; `src/report.py:920-924`**
- **Qué está mal:** la parte de I10 que comprueba la cadencia solo corre si la variante declara `decision_points`, y ese campo es opcional. `build_report`, para una sola regla, nunca llama a `assert_causal`.
- **Riesgo:** una variante F8.1 sin `decision_points` pasa sin que se compruebe su cadencia [LEÍDO].
- **Regla:** I10.
- **Arreglo mínimo:** que la ficha 32 declare `decision_points=intraday.cadence_decision_points`. Opcional: dar error si una variante intradía con cadencia no la declara.

**H5 — baja — `src/backtest.py:166-168`**
- **Qué está mal:** con `n_hours`, el control solo revisa el caso «menor que» las horas de la vela. Por eso, velas de 4h declaradas como `"1h"` se aceptan con un simple aviso.
- **Ejemplo [MEDIDO]:** salen «918 missing bars». El saldo diario es idéntico, pero las conversiones de velas a días quedan mal: un horizonte de 30 velas daría 2 días en lugar de 5. La purga sigue siendo de 21 días, porque es el mínimo.
- **Regla:** C4 y C5.
- **Arreglo:** dar error si `n_hours` es mayor que las horas de la vela, como ya hace `drop_incomplete_bars`.

**H6 — baja — `src/report.py:733` (`fall_inside_day`), que usa `drawdown_stats` (`report.py:116`)**
- **Qué está mal:** las horas de pico y de fondo usan como etiqueta la apertura de la vela, cuando el valor se mide en la apertura siguiente. Además, el reloj inicial es «primera vela − 1 día». Las horas quedan corridas una vela [LEÍDO].
- **Impacto:** es solo informativo (C19).

**H7 — baja — tests (`tests/test_intraday_engine.py:185-215, 357-394`; `tests/test_intraday_report.py:353`)**
- **Comparación con la segunda implementación:** solo compara el saldo, no `cost_usdt` ni `late_marks`/`empty_days`. Además, `drop[:30]=False` impide que alguna vez falte la vela de `start`.
- **Pruebas de fuga:** solo cortan a las 12:00. No hay prueba de fuga para el interruptor ni para los benchmarks.
- Mis pruebas cubren estos huecos y pasan. Conviene añadirlas a los tests.

**Otro punto, sin hallazgo [LEÍDO]:** con `end_mark_early`, la estrategia se valora en la última vela anterior a `end` (por ejemplo, el 29 a las 20:00), mientras que los benchmarks 1-2 se valoran el 30 a las 00:00. Son 4 h de diferencia en la última fila, y quedan anotadas en el meta.

## Respuestas a–g

**a. NaN de funding en `join_non_candle`** — `features.py:70-88`, prueba propia `fund.py` [MEDIDO].
- **Serie con NaN:** se acepta. Solo da error si falta un timestamp dentro del tramo de la serie (lo probé: «1 of 111 bars … have no value»).
- **Velas anteriores al primer pago:** quedan en NaN sin aviso. Probé 16 velas, tanto con NaN explícito como con la serie empezando más tarde. Las velas posteriores al último valor también se aceptan en NaN (87 en mi prueba).
- **¿Puede una señal leer NaN como 0 sin avisar?** Sí, si la regla compara (H2). Si la regla propaga el NaN, el motor da error.
- **Valores de C12:** coinciden con «los 3 pagos anteriores estrictamente al cierre» en 4h y en 1h, con tolerancia exacta.

**b. Límite de espera de `run_notebook.py`** — `scripts/run_notebook.py:111, 145` [MEDIDO con kernel falso].
- El límite es por mensaje, de 3.600 s. No hay límite por celda.
- Una celda que trabaja 2 h sin imprimir: a la hora salta `queue.Empty` sin capturar, se apaga el kernel y se escribe el archivo.
- **Qué queda guardado:** las salidas nuevas hasta la celda anterior. La celda cortada y las siguientes conservan las salidas viejas o quedan vacías, sin marca de error.
- Una celda que imprime al menos una vez por hora puede correr sin límite.

**c. Tests de fuga con corte a media jornada** [LEÍDO].
- **Motor:** `test_future_bars_do_not_change_the_past_cut_at_midday`. Corta a las 12:00 en 3 fechas, con un factor por vela y por columna de U(0,6; 1,4) sobre OHLC.
- **Funding:**
  - en `bar_funding_signal`, cortes a las 12:00 y a las 04:00 con U(0,5; 1,5) por pago;
  - a través del motor, un solo corte a las 12:00 con un factor único de −3,0 para todos los pagos posteriores.
- **Walk-forward:** `test_refit_never_sees_a_future_cut_at_midday`. Un solo corte, a las 12:00 del día anterior al pliegue 3, con U(0,7; 1,3) por vela y por columna.
- **Interruptor y benchmarks:** no tienen prueba de fuga.

**d. Segunda implementación de los tests** — `test_engine_matches_an_independent_loop` [LEÍDO].
- Compara 24 series. 23 tienen huecos; solo la semilla 4 no tiene ninguno.
- Nunca falta la vela de `start`.
- **Lo que comparte con el motor:** el generador `gbm4`, `REAL_COST` (`src.costs.per_side_parts`), la misma fórmula de tamaño `min(eq, eq/(1+c))` y el mismo autor.
- Solo compara `equity_usdt` y el número de filas.

**e. ¿Falla algún test si N5 contara idas y vueltas desde velas?** [LEÍDO + MEDIDO]
- No hay ningún test intradía sobre el conteo de idas y vueltas.
- En long/flat, contar transiciones 0→1 en `bars` da exactamente lo mismo que contar desde operaciones: 202 = 202 = 202 en mi informe de 4h. Por eso un conteo «desde velas» no cambiaría el número.
- La única protección estructural es que `daily` no tiene `executed_position`, así que leerlo da `KeyError` (`test_intraday_daily_table_has_no_executed_position`).

**f. Qué corridas comprueban I10 solas y cuáles dependen de una llamada manual** [LEÍDO].
- **Automáticas:** `search.run_search` con `check_causal=True` (por defecto), en cada pliegue y cada variante (`search.py:409-411`). Esto cubre `build_search_report`, en modo expanding y rolling.
  - La vela que no abre a las 00:00 es obligatoria.
  - La cadencia solo se comprueba si se declara `Variant.decision_points`.
- **Manuales:** `build_report` (una regla), el interruptor, el costo ×3 y `f81_ridge.benchmark_oos` (que hoy da error en 4h, H3).

**g. ¿Los benchmarks al azar pagan los mismos costos y sufren los mismos huecos?** Sí [MEDIDO].
- En 20 corridas, todas tienen el mismo índice de velas y de días que la estrategia, la misma fracción de costo y el mismo `cost_scale`.
- La exposición media es idéntica: 0,5129 frente a 0,5129.
- Corren sobre las mismas `bars` con `bar_size` (`report.py:249-263`, `verdict.py:434`).

## Recorrido del dato: dónde recibe días y dónde velas [LEÍDO + MEDIDO]

**Recibe días (filas diarias de `intraday.daily_rows`, `intraday.py:105`):**
- Entrada a los días: `backtest.py:350` y `daily_returns` (`backtest.py:359`, con la guarda de `intraday.py:161`).
- Sharpe √365: `report.py:260` y `:270`.
- `metrics_row` (`:461`): saldo, CAGR, drawdown, Sortino y costos.
- Años: `yearly_returns` (`:505`) y Sharpe sin el mejor año (`:519`).
- Bootstrap en bloques de 20 días: `:564` y `:576`.
- DSR y n_obs: `dsr_block` (`:595`) y `search_dsr_block` (`:651`).
- `test_days` (`:431`), usado por N5 en `:963` y `:1166`.
- `check_same_dates` (`:451`) y `_fold_table` (`:1019`).
- Selección dentro de la muestra: `search.py:260`.
- Interruptor: `kill_switch.py:73`, con la salida en `:97`.
- Camino de `phase_label_inputs`: `dsr_block`/`search_dsr_block` en `verdict.py:464-466`.

**Recibe velas:**
- Idas y vueltas: `report.py:161`, con operaciones y `bars`.
- Exposición ponderada por tiempo: `:496`.
- Rachas al azar: `:228`, `:240`, y `verdict.py:434` en `_pct_max_n`.
- Caída dentro del día: `:733`.

**Unidades de calendario:**
- Purga: `search.py:203`, con corte en `:402` y `:405`.
- Horizonte de la etiqueta: `bars_to_days` (`intraday.py:53`, `search.py:152`).

**Medido en un informe de 4h con huecos:**
- 731 días = filas diarias = n_obs del DSR = días de prueba de N5. Hay 4.176 filas de velas.
- El Sharpe del informe es 0,6834, igual al Sharpe √365 de las filas diarias. Si se calculara sobre velas daría 0,2955 con √365 y 0,7239 con √2190, así que la diferencia se notaría.
- `phase_label_inputs` con n_final = 7 recalcula el DSR y el percentil. Si por error recibe velas de 1d, da error («every active day needs a previous bar»).

## Pruebas que corrí

Todos los scripts están en `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\565590376457\scratchpad\rev\`.

- **`ref_daily.py`:** saldo diario escrito desde cero a partir de C1, C2 y C6, en 200 series (160 de 4h y 40 de 1h).
  - Huecos al azar del 0 al 20 %; velas de 00:00 borradas con probabilidad hasta 0,8; de 1 a 3 días enteros seguidos.
  - Falta la vela de `start` en 129 series y falta el día entero de inicio en algunas.
  - Falta la vela de `end` en 124 series y faltan los últimos días en otras.
  - Hay cambios de posición forzados justo antes de cada hueco.
  - **Resultado:** las 200 coinciden: saldo con error relativo 0,0, `cost_usdt`, `late_marks`, `empty_days`, `end_mark_early` y número de filas. Un primer desajuste en 16 casos venía de mi propia referencia (dónde va el costo de la venta final cuando falta `end`); lo corregí y quedaron todas iguales.
- **`leak.py`:**
  - Motor e interruptor: 74 cortes en 4h y 1h, a todas las horas de 4h y cada 5 h en 1h, con un factor U(0,5; 1,5) por vela y por 5 columnas (incluido el volumen). Cero violaciones en posiciones, saldo por vela, filas diarias con `mark_time` ≤ t e interruptor.
  - Interruptor con huecos: 60 series y 51 disparos. Ninguna decisión usa una marca diaria antes de que exista. Los 10 avisos de mi primer control eran ventas propias de la estrategia en la hora de la marca (`exit_caused_by_switch=False`), igual que en 1d.
- **`fund.py`:** fuga de funding con 54 cortes en 4h y 245 en 1h, alterando los pagos desde el cierre de t: cero violaciones. Incluye la prueba de NaN de la pregunta a.
- **`wf.py`:** walk-forward con una variante reajustada y dos fijas, en modo expanding y con huecos. 72 cortes a 6 horas distintas, alrededor de la purga, del día anterior y dentro del pliegue. Cero cambios en lo elegido, en el Sharpe dentro de la muestra, en el objetivo y en las posiciones hasta t. Límite: todos los pliegues eligieron la misma variante.
- **`trace.py`:** recorrido de un informe de 4h y de los benchmarks al azar (descrito arriba).
- **`nbt.py`:** límite de espera de `run_notebook` con kernel falso (H1). **`timing.py`:** costo en tiempo de una corrida al azar. **`mis.py`:** tamaño de vela mal declarado (H5).
- Suite completa: 919 tests pasan.

## Qué no revisé

- No corrí un kernel `cql-venv` real.
- No revisé el modo rolling con pruebas de fuga.
- No probé 1h dentro de `build_search_report`.
- No hice pruebas de mutación del código.
- No revisé `docs/backtester.md` frase por frase.
- No revisé los costos reales con impacto en la referencia: usé un costo plano de 10 pb.
- No revisé si los datos reales de 1d y 4h coinciden a las 00:00 (eso es del gate (a) de M1).
- No revisé la ruta de pooling (PC1–PC4), que no está en este diff.
- Por las reglas del CLAUDE.md, este informe debería guardarse tal cual en `C:\Users\Ivan Alejandro\Downloads\`. Como revisor de solo lectura no lo escribí; le toca al agente principal.

---

## Nota de Claude Code

Función `daily_rows` de `src/intraday.py` (líneas 105–158, commit 846ac3e), copiada literal:

```python
def daily_rows(times, values, bar_costs, start, end) -> tuple[pd.DataFrame, dict]:
    """One row per calendar day from the marks of a bar-by-bar account (protocol I3; decision C1).

    Inputs (the account of ``backtest`` on intraday bars, n segments):

    - ``times``: n + 1 mark times, the open of each segment and the exit of the last one (the open of the
      bar that only gives the last price);
    - ``values``: n + 1 equity values at those times, **before any trade at that open**: the initial balance
      at the first open, then the equity of each segment valued at its exit (the last one net of the sale of
      ``close_at_end``);
    - ``bar_costs``: n costs, paid at the open of each segment (the last one includes the final sale);
    - ``start`` / ``end``: dates at 00:00 UTC; the rows are the days ``start, ..., end - 1 day``.

    V(D), the equity at 00:00 UTC of day D, is the mark at the first existing open of day D; if day D has no
    mark, the mark at the last open before D (the initial balance before the first open). Row D runs from
    V(D) to V(D + 1): ``equity_usdt`` = V(D + 1); ``cost_usdt`` = the costs paid at the opens between those
    two marks (a sale at exactly 00:00 belongs to the day it opens); ``mark_time`` = the time V(D + 1) was
    measured. So every calendar day has exactly one row and the returns of the rows chain without a hole.

    Also returns ``{"late_marks", "empty_days", "end_mark_early"}``: days of ``[start, end)`` whose first
    bar does not open at 00:00; days of ``[start, end)`` with no bar; and True if the last mark is before
    ``end`` (the bar at ``end`` is missing, C2).
    """
    t = pd.DatetimeIndex(times)
    v = np.asarray(values, dtype=float)
    c = np.asarray(bar_costs, dtype=float)
    n = len(c)
    if len(t) != n + 1 or len(v) != n + 1:
        raise ValueError("need n + 1 mark times and values for n bars")
    if not (t.is_unique and t.is_monotonic_increasing):
        raise ValueError("mark times must be strictly increasing")
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start != start.normalize() or end != end.normalize() or not start < end:
        raise ValueError("start and end must be dates at 00:00 UTC with start < end")
    if t[-1] > end:
        raise ValueError("a mark after end: nothing after end may be read (C2)")
    days = pd.date_range(start, end, freq="D")                   # the n_rows + 1 points V(start) .. V(end)
    first = np.asarray(t.searchsorted(days, side="left"))        # first mark at or after 00:00 of D
    t_first = t[np.minimum(first, len(t) - 1)]
    inside = (first < len(t)) & np.asarray(t_first < days + DAY)
    k = np.where(inside, first, first - 1)                       # -1: before the first mark (initial balance)
    late = inside & np.asarray(t_first != days)
    marks = np.r_[v[0], v][k + 1]                                # k = -1 -> the initial balance (before any trade)
    cum = np.r_[0.0, np.cumsum(c)]                               # costs paid at opens 0 .. j-1
    kk = np.maximum(k, 0)
    rows = pd.DataFrame({
        "cost_usdt": cum[kk[1:]] - cum[kk[:-1]],
        "equity_usdt": marks[1:],
        "mark_time": pd.DatetimeIndex([t[j] if j >= 0 else pd.NaT for j in k[1:]]),
    }, index=days[:-1])
    rows.index.name = "time"
    counts = {"late_marks": int(late[:-1].sum()), "empty_days": int((~inside[:-1]).sum()),
              "end_mark_early": bool(t[-1] < end)}
    return rows, counts
```

Duración de la revisión: unos 13 min 13 s (793 s según el registro del subagente; lanzado a las 04:13:33 UTC del 2026-12-15 y terminado hacia las 04:27 UTC). Usó 46 llamadas a herramientas.
