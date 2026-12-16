# Revisión R3 (independiente) — fichas 31–33, su código y el notebook de preflight (Fase 6, M3)

Revisado: rama `feat/phase-6-m3-cards`, HEAD `d9983f1`, el 2026-12-15. Solo lectura sobre el repo (al terminar, `git status` sigue limpio). Mis scripts y archivos inventados están en la carpeta temporal `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\572438522535\scratchpad\rev\`. No cargué nada de `data/`.

Etiquetas: [MEDIDO] = lo corrí; [LEÍDO] = archivo:línea o notebook[celda]; [SUPUESTO] = no comprobado.

## Veredicto (3 líneas)

1. **No se puede sellar tal como está.** El §2 de las fichas 31 y 33 dice que nunca se imprimió un retorno en 4h. Es falso: el notebook 12 ya publicó resultados de SMA(20 velas) en 4h y 1h sobre BTC. Además, la lista de lo ya visto (también en el encabezado del plan y del protocolo §12) deja fuera los precios de 1h de BTC y ETH y los valores de funding.
2. **El código y los conteos están bien.** Mis versiones independientes coinciden en 1.980 de 1.980 comparaciones sobre 220 series inventadas. La prueba de cambio de forma no encontró información del futuro (2.700 de 2.700 comprobaciones). El notebook corre, imprime solo lo permitido y se detiene donde S6 y S16 lo piden.
3. **Arreglos menores antes del sello:** la llamada `phase_label(...)` tal como está escrita en las fichas falla; falta decir qué N del DSR rige si corre una ficha A2; el notebook no impide correrlo antes del sello; un comentario dice "costs × 1" donde es × 2.

## Tabla de hallazgos

| ID | Gravedad | Archivo y línea | Qué está mal | Evidencia | Arreglo mínimo |
|---|---|---|---|---|---|
| H1 | **alta** (hace falsa una ficha sellada) | `31_f62_extreme_funding_4h.md:55-61`; `33_f43_breakouts_4h.md:52-57`; encabezado de `cards-decisions-f6.md:10-13`; y como contexto `phase-6-plan.md:3`, `evaluation-protocol.md:71,793` | (a) "No 4h signal, return [or funding value] of the development window has been printed" es falso tal como está escrito. (b) La lista "What was already seen" omite que ya se cargaron y analizaron: BTC spot 1h → 4h con SMA(20 velas) long/flat en 1h, 4h, 1d y 1w, spot y perp, con CAGR, drawdown, 123 idas y vueltas por año en 4h, costo, break-even y benchmark aleatorio (nb12); retornos de BTC 1h (nb09, nb15, nb16; nb16 cargó el mismo archivo de 72.540 velas 1h); retornos de ETH 1h y 1d (nb09, nb15, nb16, nb01); valores de funding de BTC (nb05, nb12, nb16 ADF/KPSS). (c) nb12 ya imprimió "16 empty bins + 38 bars with missing hours" en 4h, que son justamente los 54 de la compuerta (a), antes de que se escribieran sus umbrales. | [LEÍDO] nb12[10], [23], [25], [28], [53], [55], [63], [66]; nb09[3]; nb15[2], [4]; nb16[4], [6], [46]; nb05[7] | En §2 de 31, 32 y 33, y en el encabezado del archivo de decisiones: (1) acotar a "of this card's signal"; (2) agregar una línea de divulgación con nb12 (SMA(20 velas) en 4h/1h/1w; 4h: 123 idas y vueltas por año; ventana 2018-01-08 → 2026-11-16, incluido el bloque visto), nb09/15/16 (1h de BTC y ETH) y nb05/16 (valores de funding); (3) decir que las frases del encabezado del plan y del protocolo §12 son inexactas (el plan no se edita: se divulga aquí). Esto no cambia ningún umbral. |
| H2 | media | `trial-counter.md:11`; protocolo 5.2 (tabla), I9 | Las reglas direccionales de nb12 sobre BTC (SMA(20 velas) en 1h, 4h y 1w; spot y perp) no tienen fila propia. Solo las cubre "Phase 1 (N unknown, counted as 1)". Con I9 el tamaño de vela ya no separa contadores. | [LEÍDO] nb12[0], [10]; `experiments/13_market_profile.md:12` (nb13 es entregable de Fase 1); `experiments/12_cost_and_timing_sensitivity.md:131` | No elijo el número (ver pregunta 3). Mínimo: decirlo en §5b de las fichas y que el dueño decida si "≥ 33" queda como piso o si se suma algo. |
| H3 | media | `31:228`, `32:238`, `33:193` | `verdict.phase_label(**verdict.phase_label_inputs(rep, bars, n_final=N_final))` lanza `TypeError`: faltan `run_status` y `verdict`. | [MEDIDO] `calls.py` en las 3 fichas; el nb26[8] lo llama bien | Escribir `verdict.phase_label(run_status=verdict.RUN, verdict=v, **verdict.phase_label_inputs(rep, bars, n_final=N_final))`. |
| H4 | media (puede cambiar el N del DSR y por tanto (ii) y la etiqueta) | `32:217, 262-263`; `33:176, 213-214`; `cards-decisions-f6.md:33` (S15) y §3 | "+2 si la ficha 31 corre" no dice si cuenta la versión 1h (A2) de la 31, ni en qué orden corren las fichas A2 dentro del orden D3 de M4. Si 31-1h corre antes de la 32, el N de la 32 queda ambiguo (43 o 45). | [LEÍDO] plan §4 paso 4 ("4h and A2 survivors, in D3 order") | Una línea en S15 o en las fichas, por ejemplo: "una ficha A2 ocupa el lugar de su modelo en el orden D3, y sus variantes suman al N de las fichas que corren después". Decisión del dueño. |
| H5 | media | `notebooks/31_33_phase6_preflight.ipynb` celda 2 | Nada impide correr el notebook antes del sello: no revisa el árbol limpio, ni que el Status de las fichas diga sellada, ni que el commit del sello sea ancestro de HEAD. | [MEDIDO] la copia corrió completa en HEAD `d9983f1` (sin sellar) | Agregar `assert git("status", "--porcelain") == ""` y comprobar que el Status de las 3 fichas contenga "sealed" (o comparar el sha de las fichas con el del sello). |
| H6 | baja | `src/phase6_preflight.py:35` (también el docstring de la línea 9) | `COST_PER_ROUND_TRIP_PCT = 2/5  # ... costs × 1`: 0,40 % por ida y vuelta es costos **× 2** (20 bps × 2). | [LEÍDO] plan D5 "0.40 % (costs ×2)", D6 "20 bps"; `costs-and-evaluability.md:25` (1 ida y vuelta por año: × 1 = 0,20 %, × 2 = 0,40 %) | Cambiar el comentario a "costs × 2 (2 × 20 bps)". El valor es correcto. |
| H7 | baja | `33:128-130` | La línea "Twins" cita "plan D13", pero el D13 del plan de Fase 6 es la etiqueta; el de gemelos es el D13 del plan de Fase 5. Ninguna decisión S ni C trata a los gemelos en 4h. No se fija la unidad del acuerdo (el protocolo 6.a dice "% of days", la ficha dice "on the same 4h bars") ni la ventana. | [LEÍDO] `phase-5-plan.md:37`; `phase-6-plan.md:39`; protocolo 6.a | Citar "phase-5-plan D13" y fijar unidad y ventana (por ejemplo, % de velas 4h dentro de la ventana fuera de muestra). Que cuente o no para el contador: ver pregunta 10(b). |
| H8 | baja | `31/32/33:25-29` | Los sha256 de los documentos que gobiernan son del blob de Git (LF). En esta copia de Windows (CRLF), `sha256sum` da otro valor para el protocolo, el plan y el archivo C. Las fichas 25–27 sí decían "Git blob sha256". | [MEDIDO] `git show HEAD:<f> \| sha256sum` coincide en los 4; el archivo en disco difiere en 3 | Escribir "Git blob sha256 (`git show HEAD:<file> \| sha256sum`)". |
| H9 | baja | `cards-decisions-f6.md:42`; `31:78` | El sha256 del funding (`ca0157…`) no aparece en ninguna salida guardada de notebook; su origen no se puede rastrear. Los de 1h (`f84a…`) y 1d (`73e8…`) sí los imprimió nb27[3]. | [LEÍDO] grep en notebooks/experiments | Decir cómo se obtuvo. El notebook lo verifica al correr, así que no es grave. |
| H10 | baja | S6 (`cards-decisions-f6.md:24`); notebook celdas 4 y 6 | Antes de detenerse por S6, el notebook ya imprimió los conteos de funding faltante (S7) y "assert_causal passed". S6 dice "before printing any count". Además, S6 no dice qué se hace después de un error de preparación. | [MEDIDO] escenario `late_funding` | Precisar "any count of section 5 (gates)". Con los datos reales S6 no debería poder dispararse [SUPUESTO: las señales solo son NaN durante el calentamiento, que termina antes de 2020]. |
| H11 | baja | S17 (`cards-decisions-f6.md:35`); el comentario de cabecera de cada ficha | Lo que se llena después del sello son "la tabla y las líneas de estado" de §5. No se dice dónde van las marcas de tiempo (8.1.d) ni los hashes pre-run/run del preflight (8.1.b); las fichas 25 y 27 los pusieron en §5. | [LEÍDO] | Agregarlos a las "foreseen lines" o mandarlos a §7/§8. |
| H12 | baja | `trial-counter.md:9` | El encabezado de la columna sigue diciendo "(spot 1d dev)" aunque I9 la volvió de todos los tamaños de vela. No hay filas "planned" para 31–33 en el sello (en Fase 5, P20 las exigía; S no dice nada). | [LEÍDO] | Opcional. |

## Respuestas a las 10 preguntas

### 1. Conversión

Todo número, ventana, fecha, semilla, umbral y criterio de 31–33 sale de 25–27 con D3.1, I5, C y S. No encontré ninguna diferencia sin respaldo.

- Días: 1.794 y 2.160 [MEDIDO].
- SE 0,4511 y 0,4111; umbrales 0,742 y 0,676 [MEDIDO].
- SR₀: 0,9636 (N 35, SE 0,451); 0,8781, 0,8873, 0,9117, 0,9190 y 0,9259 (N 35, 37, 43, 45 y 47, SE 0,411) [MEDIDO con `metrics.expected_max_sharpe`]. Coinciden con 0,964 / 0,878 / 0,887 / 0,912 / 0,919 / 0,926.
- Semillas = número de ficha (+100 … +400), como P4.
- `train_start`, pliegues, λ, q, H, `min_periods`, canales y costos: iguales a 25–27 [LEÍDO].

Excepciones, todas con respaldo:

- La cadencia de 28 h (D3.1, C11).
- La señal de funding como "últimos 3 prints antes del cierre" (D3.1, I7, C12). A 1d es exactamente el `funding_day` de la ficha 25.
- La primera vela en 04:00 (S12).
- La purga de 31 días (S10; I5 pide ≥ max(21, 6)).
- La línea de gemelos de la 33 (ver H7 y la pregunta 10(b)).

Unidades:

- Correctas: 10/30 velas = 40 h / 5 días; 180 = 30 días; 200 = 33,3 días; 20 = 80 h; 55 = 9,2 días; la etiqueta abarca 31 velas = 6 días (`bars_to_days`).
- Correctos los avisos de que `n_active` y `nan_days` cuentan velas.
- Única unidad equivocada: el comentario "costs × 1" de H6.

### 2. Afirmaciones sobre el pasado

| Afirmación | Veredicto | Cita |
|---|---|---|
| Plan:3, protocolo:71 y :793: "before any 4h, 1h or ETH prices or returns are loaded for research" | **Falsa** tal como está escrita | nb09[3] (BTC/ETH 1h, 2018 → 2026-11-23); nb12[4], [10], [23] (BTC 1h → 4h y estrategias); nb15[4] (BTC/ETH 1h); nb16[4] (BTC 1h, 72.540 velas); nb01[7] (ETH 1d) |
| Plan:3, protocolo:793: "Only metadata … had been seen, in notebook 20" | **Falsa** | lo mismo |
| Plan:3: los umbrales de (a) se escribieron "without consulting those rows" | No comprobable. Pero nb12[10] ya mostraba 16 + 38 velas 4h incompletas o vacías, que es la métrica de (a) | nb12[10] |
| Decisiones:3-4: fijado antes de cualquier señal 4h y de cualquier conteo | No contradicha: 09740a5 (15:21) va antes que d97334c (15:39), d4d6874 (15:41) y d9983f1 (15:45); ningún notebook tiene salidas de 31–33. No se puede probar del todo | `git log` |
| Decisiones:4: "First commit of the branch" | Verdadera | `git log faa3b62..HEAD` |
| Decisiones:5-6: confirmación del dueño ("ok, confío en ti") | No comprobable | — |
| Decisiones:9: main = faa3b62, 980 tests | Verdadera: 1.072 recolectados − 92 nuevos = 980 | [MEDIDO] `pytest --collect-only` |
| Decisiones:10-13: 1.851, ≈ 231, 15,6 %; con 54 faltantes ≈ 225, 15,2 %; pasa (b) y (c) con cualquier lectura | Verdadera: 1.851 → 231,375 → 15,6392 %; 1.797 → 224,625 → 15,1830 %; floor 231 / 224 | [MEDIDO] `decision_counts` y un bucle en Python puro |
| Fichas §2: §0-5 escritas después de d97334c | Verdadera (orden de commits) | `git log` |
| Fichas §2: antes de cualquier señal o conteo 4h de esta ficha en datos de mercado | No contradicha; no comprobable del todo | — |
| 25: 28/13; 27: 30/16 | Verdadera | `25:125-126`, `27:102-103` |
| 26: 22 idas y vueltas, inconcluso N5, Sharpe 1,169, tasa ≈ 0,14, B5 1,127 | Verdadera | `26:249-252, 259, 349` |
| M1: primera vela completa 2017-08-17 04:00, 54 de 18.167, racha más larga 9 velas = 36 h desde 2018-02-08, (a) pasó | Verdadera | nb27[7], [9], [11], [17] |
| 31:59-60: del funding solo se vio la metadata (nb20 y nb25) | **Incompleta y engañosa**: los valores se analizaron en nb05, nb12 y nb16[46] | nb16[46]; nb05[7], [10]; nb12[7] |
| 31:60-61: "No 4h signal, return or funding value of the development window has been printed" | **Falsa** en cuanto a retornos 4h (nb12[23], [28], [53], [55]: CAGR, drawdown y break-even de SMA(20 velas) 4h, y la mediana de \|retorno 4h\| = 49,75 bps en nb12[20]) y en cuanto a valores de funding. Verdadera solo para la señal de esta ficha | ídem |
| 33:56-57: "No 4h signal or return …" | **Falsa** en cuanto a retornos 4h; verdadera para la señal de esta ficha | ídem |
| 32:63-64: features y pronósticos 4h nunca calculados | Verdadera según el repo | — |
| 31:82, 32:82, 33:74: 54 faltantes (0,30 %), racha de 9 desde 2018-02-08 | Verdadera | nb27[9], [11] |

### 3. Contador

Reglas direccionales sobre BTC con resultado visto:

| Notebook | Regla | Instrumento | Vela | Ventana | ¿En `trial-counter.md`? |
|---|---|---|---|---|---|
| 10 | MA200 (±2 %), terciles de σ30, tramos de drawdown: retorno medio del día siguiente por etiqueta (descriptivo, "no strategy") | spot | 1d | 2017-08-17 → 2026-11-24 | No explícito (¿"Phase 1 = 1"?) |
| 12 | SMA(20 velas) long/flat, versiones A–D (A = ejecución en la misma vela, demostración de sesgo) | spot y perp | 1h, 4h, 1d, 1w | spot 2018-01-08 → 2026-11-16; perp 2020-01-27 → 2026-11-16 | Solo dentro de "Phase 1 (N unknown, counted as 1)" |
| 17 | SMA(20) | spot | 1d | 2017-08-17 → 2025-11-30 | Sí, 1 |
| 18 | 12 largos de SMA | spot | 1d | desarrollo | Sí, 12 |
| 19 | walk-forward (4 meta-reglas) | spot | 1d | desarrollo | Sí, +4 |
| 22 | SMA(20), reproducción | spot | 1d | 3 ventanas | Sí, +0 |
| 23 | TSMOM(20) | spot | 1d | 2020 → 2025-11-30 | Sí, +1 |
| 24 | z-score −2/0 | spot | 1d | 2020 → 2025-11-30 | Sí, +1 (24b: solo posiciones, "not a trial") |
| 26 | ridge × 5 + B1–B5 + 1 cambio | spot | 1d | 2020 → 2025-11-30 | Sí, +11 |
| 25, 27 (nb 25_30) | solo posiciones | spot | 1d | — | +0 |
| Protocolo v1.1 y v1.2 | meta | — | — | — | +1 y +1 |

Suma de las filas: 18 + 0 + 1 + 1 + 1 + 0 + 11 + 0 + 1 = **33**. Los números 35, 43, 45 y 47 cumplen 5.2.a (después = antes + N), 5.2.e(a) (direccional aunque la señal lea funding), I9 (4h suma al mismo contador) y D7 (+1 por cada benchmark B1–B5 reajustado; la 32 suma 10) [MEDIDO, aritmética].

Lo que queda ambiguo, sin que yo elija número:

- (i) Si I9, que une los tamaños de vela, obliga a sumar explícitamente las variantes de nb12 en 1h, 4h y 1w (y las de perp, que 5.2.e(a) manda a este contador), o si "Phase 1 counted as 1" las sigue cubriendo como piso. El "≥ 33" sigue siendo una cota inferior verdadera en cualquier lectura, pero el N que entra al DSR es ese piso.
- (ii) La definición de dataset de I9 incluye el "block (development)", y la ventana de nb12 entraba en el bloque visto.
- (iii) Si el acuerdo de gemelos de la 33 suma (pregunta 10(b)).

### 4. Código: mis versiones contra las del repo

Escribí en Python puro la cadena de funding (prints → suma de 3 → percentil → señal), F4.3, `preflight_counts`, `decision_counts`, las compuertas con `Fraction`, `card_route` y F8.1-4h (features, etiqueta, estandarizador, ridge por mínimos cuadrados aumentados, B1–B5 y la cadencia por bucle).

Probé 220 series inventadas: velas faltantes al azar y rachas largas; tramos sin ninguna vela de decisión; prints faltantes con desfases de ±40 ms; funding que empieza tarde; empates de funding (valores enteros); empates de canal (precios enteros); ventanas al azar. En F8.1, 22 de los 220 casos usan las ventanas de la ficha (200/30/200/20, h = 30) y los demás, ventanas chicas. Hay 6 tipos: ridge, B1, B2, B3, B4 y B5.

| Familia | Coinciden | Difieren |
|---|---|---|
| Cadena F6.2 (funding y señal) | 220 | 0 |
| F4.3 | 220 | 0 |
| `preflight_counts` | 440 | 0 |
| `decision_counts` | 220 | 0 |
| Compuertas b/c (enteros y estimación ×0,125) | 440 | 0 |
| `card_route` | 220 | 0 |
| F8.1-4h (pronóstico y señal) | 220 | 0 (diferencia máxima de pronóstico 8,3e-16) |

[MEDIDO] `indep.py`. Además, los 92 tests de las dos suites nuevas pasan [MEDIDO].

### 5. Información del futuro

No encontré ninguna. Mi prueba: en 60 series cambié la forma de todo lo posterior a un corte t (otro nivel, otra tendencia, otra volatilidad), incluido cada print con hora ≥ cierre de t, el del cierre inclusive. Comprobé:

- la señal de F6.2 vía `join_non_candle`;
- F4.3 (20/10 y 55/20);
- el ajuste de F8.1 (ridge y B5): idéntico si las velas de entrenamiento son las mismas;
- la señal de F8.1 hasta t;
- `decision_counts` y `preflight_counts` agregando o quitando velas después de `end`.

Resultado: 2.700 comprobaciones, 0 fallas [MEDIDO] `future.py`. El print de las 08:00 no entra en la vela de las 04:00, que cierra a las 08:00; sí entra en las 6 velas siguientes (I7 estricto) [MEDIDO].

Por lectura: la etiqueta solo se usa dentro de `make_rule`, con `purged_train_bars`, que corta en a − 31 días. El percentil solo mira el pasado. `stitch_target` usa la señal de la vela anterior [LEÍDO] `search.py:270-296`, `f81_ridge.py:112-122`.

### 6. Llamadas escritas en las fichas (datos inventados, n_reps = 20)

Todas corren tal como están escritas, salvo `phase_label` (H3):

- Corren: `build_search_report` de las 31, 32 y 33; `f81.benchmark_oos(..., label_horizon_days=intraday.bars_to_days(31, "4h"), bar_size="4h")`; `f81.criterion_iv`; `verdict.criteria_from_report(... percentile_source="max of N, main")`; `verdict.verdict`.
- Lo que la ficha 32 afirma se cumple: pasar `label_horizon_days` y `label_horizon_bars` juntos lanza error; la configuración guardada queda con purga 31 y horizonte 6 días.
- Las tres llamadas `verdict.phase_label(**verdict.phase_label_inputs(...))` → `TypeError`.
- Las mismas, con `run_status` y `verdict` como en nb26 → funcionan.
- La señal 1 antes del inicio de la 32 (decisión del martes 08:00) se ve en el informe: "signal at the close before the start: (2019-12-31 20:00, 1.0)".

[MEDIDO] `calls.py`.

### 7. Notebook (copia con archivos inventados)

En la copia solo cambié las rutas de datos, los sha esperados y la comprobación de que el archivo de decisiones contiene esos sha. Todo lo demás corrió tal cual [MEDIDO] `nbrun.py`. El original no tiene salidas: todas las celdas tienen `outputs: []` y `execution_count: null` [MEDIDO].

- **Datos normales:** termina. Imprime solo marcas de tiempo, HEAD, versiones, sha, "assert_no_holdout passed", la primera y la última vela, los conteos de funding faltante (S7), "assert_causal passed" por variante, las tres tablas, la línea D14 y el estado y la ruta de cada ficha. No imprime precios, retornos ni fechas de operaciones. Cuenta exactamente lo que definen las fichas: `preflight_counts` sobre [2021-01-01, 2025-11-30) y [2020-01-01, 2025-11-30); `decision_counts` en "existing" con "scheduled" solo informativo; (b) usa floor y (c) el valor exacto.
- **S6 (funding desde 2021-06):** se detiene con `RuntimeError` en la 31 antes de cualquier tabla. Antes había impreso S7 y un "assert_causal passed" (H10).
- **S16 (una vela 1h en 2025-12-01):** se detiene con `HoldoutViolation` al cargar, antes de construir las velas 4h.
- **Qué impide correrlo antes del sello:** nada en el código (H5). Solo el proceso.

### 8. Sello (S17 frente a 4.3.b, 8.1.b y 8.1.c)

- **4.3.b:** cumple. Las idas y vueltas esperadas salen de la señal, una sola vez, y se escriben en §5 antes de la corrida (M4). Ningún parámetro cambia después de la estimación.
- **8.1.b:** cumple si el commit pre-run (hoy `d9983f1`) se rehace cuando R3 cambie el notebook, y si el diff pre-run → run solo toca salidas. Falta decir dónde se citan esos hashes y las marcas 8.1.d (H11).
- **8.1.c:** llenar la tabla de §5 después del sello es un cambio fuera de la lista permitida. 8.1.c lo admite si se registra como desviación en §8 con su motivo, y S17 lo prevé así: cumple. Un matiz de redacción: el comentario de cabecera dice que esas líneas "may change", como si ampliara la lista; conviene que diga que se registran como desviación.
- **Antes de sellar:** actualizar el sha del archivo de decisiones en las 3 fichas si R3 lo modifica.

### 9. Huecos (rutas recorridas)

- **31 y 33:** las tres salidas de `card_route` están bien definidas, también "ambas compuertas fallan" (S4). Si corren y quedan < 30: "inconclusive (N5)" y "not evaluable", y los trials cuentan.
- **32:** con la tasa supuesta de 0,25 siempre pasa (b) y (c), así que no hay ruta A2 posible.
- **Huecos que obligarían a elegir después de ver conteos:**
  - (i) el N del DSR y el orden cuando corre una ficha A2 (H4);
  - (ii) las fichas A2 en 1h se diseñan después de ver los conteos 4h. El plan lo acepta y D3.1 es mecánico, pero quedan elecciones tipo S8/S12 para 1h: por ejemplo, el percentil por vela 1h repite cada suma de funding en 8 velas, y `min_periods` 180 velas = 7,5 días;
  - (iii) S6 no dice qué se hace después de un error de preparación (en la práctica no debería ocurrir);
  - (iv) los gemelos: unidad y qué se hace con un "check" (H7);
  - (v) dónde se anotan las marcas y los hashes del preflight (H11).
- No encontré ninguna otra elección abierta.

### 10. Dos puntos abiertos

**(a) Cambio de posición al empezar un pliegue (ficha 32 §4).**

- Es lo que hace el motor: `stitch_target` toma la regla del pliegue k desde la primera apertura del pliegue [LEÍDO] `search.py:270-296`.
- Está declarado en `32:157-159` y en `docs/backtester.md` (diff de la rama), y tiene precedente en la ficha 26 §5 "Known details" (R4 hallazgo 20) y en el test `test_benchmark_oos_4h_positions_change_only_after_decision_bars`.
- Es causal: la posición nueva es la última decisión de cadencia de la regla k, con coeficientes ajustados hasta a − 31 días. No es una decisión nueva fuera de cadencia: cambia la regla, no el momento en que se decide.
- Agrega como mucho 5 cambios de posición que la estimación D14 no cuenta. No afecta las compuertas (fórmula fija) y la corrida cuenta los reales.
- Ni D3.1, ni C11, ni S lo mencionan, pero no los contradice. Opinión: aceptable tal como está declarado.

**(b) La línea "Twins" de la ficha 33 §4.**

- **Respaldo:** la ficha 27 §4 (gemelos SMA(20)/TSMOM(20), informativo, ≥ 99 % → "check"), el D13 del plan de Fase 5, el protocolo 6.a y el ejemplo literal de D3.1 "SMA(20) → 20 bars". Ninguna decisión S ni C la trata, y la cita "plan D13" apunta al plan equivocado (H7).
- **¿Regla vista o nueva?** SMA(20 velas) en 4h ya se evaluó con retornos en nb12. TSMOM(20 velas) en 4h es nueva en 4h. En las dos solo se calculan posiciones (acuerdo), no retornos.
- **¿Suma al contador?** El texto no lo resuelve. Según 5.1 (trial = resultado visto) y el precedente de nb24b (solo posiciones = "not a trial"), suma 0. Según la frase literal de 6.a ("Twins count as separate trials (5.1)"), podría sumar. S15 solo cuenta +2 para la 33. Lo decide el dueño.

## Qué no pude comprobar

- Nada sobre los datos reales: ni conteos, ni si S6 podría dispararse, ni el sha `ca0157…`, ni que los `.info.json` de las cachés coincidan con las ventanas (indirecto: nb25_30 usó el mismo archivo y la misma ventana y corrió).
- Si alguien calculó algo de 4h fuera del repo antes del sello; las confirmaciones del dueño; la frase "sin consultar esas filas".
- Que el bloque visto de nb12 cuente o no como otro dataset: es una interpretación, no un hecho.
- No corrí las suites completas, solo las dos nuevas (92 tests) y la recolección (1.072).

## Scripts usados

Están completos en la carpeta temporal `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\572438522535\scratchpad\rev\`: `indep.py`, `future.py`, `nbrun.py`, `calls.py`, `nbgrep.py` y `nbdump.py`. Se copian abajo.

### indep.py

```python
"""Independent re-implementation (reviewer R3) of the F6.2-4h chain, F4.3, F8.1-4h, decision_counts, the
gates and card_route, compared with the repo on random synthetic series. Synthetic data only.
Run with the repo's .venv: python -I indep.py <repo_root>"""
import math
import sys
import warnings
from datetime import datetime, timedelta, timezone
from fractions import Fraction

import numpy as np
import pandas as pd

REPO = sys.argv[1]
sys.path.insert(0, REPO)
from src import features, intraday  # noqa: E402
from src import phase5_signals as ps  # noqa: E402
from src import phase6_preflight as pf  # noqa: E402
from src import f81_ridge as f81  # noqa: E402

warnings.simplefilter("ignore")
H4 = timedelta(hours=4)
H8 = timedelta(hours=8)
NAN = float("nan")


def isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


# ---------------- my implementations (pure python) ----------------
def my_bar_funding(prints, opens):
    """prints: dict datetime(minute-rounded) -> value. opens: list of datetimes."""
    out = []
    for o in opens:
        c = o + H4
        # last scheduled time (00/08/16) strictly before c
        day0 = datetime(c.year, c.month, c.day, tzinfo=timezone.utc)
        cands = [day0 + timedelta(hours=h) for h in (0, 8, 16)] + [day0 - timedelta(hours=8)]
        L = max(t for t in cands if t < c)
        vals = [prints.get(L - k * H8) for k in range(3)]
        out.append(NAN if any(v is None for v in vals) else float(sum(vals)))
    return out


def my_pct(x, minp):
    past, out = [], []
    for v in x:
        if not isnan(v) and len(past) >= minp:
            out.append(100.0 * sum(1 for p in past if p < v) / len(past))
        else:
            out.append(NAN)
        if not isnan(v):
            past.append(v)
    return out


def my_f62(x, q, hold, minp):
    p = my_pct(x, minp)
    trig = [(not isnan(v)) and v <= q for v in p]
    first = next((i for i, v in enumerate(p) if not isnan(v)), len(p))
    out = []
    for t in range(len(p)):
        if t < first:
            out.append(NAN)
        else:
            out.append(1.0 if any(trig[max(0, t - hold + 1): t + 1]) else 0.0)
    return out


def my_f43(high, low, close, ne, nx):
    n = len(close)
    out, state = [NAN] * n, 0.0
    for t in range(max(ne, nx), n):
        H = max(high[t - ne:t])
        L = min(low[t - nx:t])
        if close[t] > H:
            state = 1.0
        elif close[t] < L:
            state = 0.0
        out[t] = state
    return out


def my_preflight(sig, times, start, end):
    exe = [NAN] + list(sig[:-1])
    act = [e for e, t in zip(exe, times) if start <= t < end]
    nan_days = sum(1 for e in act if isnan(e))
    pos = [0.0 if isnan(e) else e for e in act]
    rt, ch, prev = 0, 0, 0.0
    for v in pos:
        if v == 1.0 and prev == 0.0:
            rt += 1
            ch += 1
        if v == 0.0 and prev == 1.0:
            ch += 1
        prev = v
    if pos and pos[-1] == 1.0:
        ch += 1
    return {"oos_days": (end - start).days, "n_active": len(act), "nan_days": nan_days, "round_trips": rt,
            "position_changes": ch}


def is_cadence(t):
    # hours since the last Sunday 00:00 UTC; Python weekday(): Monday 0 .. Sunday 6
    since_sun = (t.weekday() + 1) % 7
    h = since_sun * 24 + t.hour
    return t.minute == 0 and h % 28 == 0


def my_decision_counts(opens, start, end):
    sched, u = 0, start - H4
    while u < end - H4:
        if is_cadence(u):
            sched += 1
        u += H4
    exist = 0
    for i in range(len(opens) - 1):
        if is_cadence(opens[i]) and start <= opens[i + 1] < end:
            exist += 1
    return {"scheduled": sched, "existing": exist}


def my_gate_b(rt, days):
    return days >= 730 and math.floor(Fraction(rt)) >= 30


def my_gate_c(rt, days):
    return Fraction(rt) * 365 * Fraction(2, 5) / days <= 25


def my_route(res):
    fb = [k for k, (b, c) in res.items() if not b]
    fc = [k for k, (b, c) in res.items() if not c]
    if fc:
        return ("not run — cost gate", "out of plan A", fb, fc)
    if fb:
        return ("not run — N5 by design", "A2", fb, fc)
    return ("run", "M4", fb, fc)


# F8.1, numpy but written independently
def my_feats(close, high, ma, sd, dd, hi):
    n = len(close)
    X = np.full((n, 4), np.nan)
    lr = np.full(n, np.nan)
    lr[1:] = np.log(close[1:] / close[:-1])
    for t in range(n):
        if t >= ma - 1:
            X[t, 0] = close[t] / np.mean(close[t - ma + 1:t + 1]) - 1
        if t >= sd:          # sd log returns: t-sd+1 .. t, each needs t-sd >= 0
            X[t, 1] = np.std(lr[t - sd + 1:t + 1], ddof=1)
        if t >= dd - 1:
            X[t, 2] = close[t] / np.max(close[t - dd + 1:t + 1]) - 1
        if t >= hi - 1:
            X[t, 3] = close[t] / np.max(high[t - hi + 1:t + 1]) - 1
    return X


def my_label(op, h):
    n = len(op)
    y = np.full(n, np.nan)
    for t in range(n - h - 1):
        y[t] = math.log(op[t + 1 + h] / op[t + 1])
    return y


def my_ridge(Z, y, lam):
    n, p = Z.shape
    yc = y - y.mean()
    A = np.vstack([Z, math.sqrt(n * lam) * np.eye(p)])
    bb = np.concatenate([yc, np.zeros(p)])
    b = np.linalg.lstsq(A, bb, rcond=None)[0]
    return y.mean(), b


def my_f81_fit(train, lam, kind, w, h):
    X = my_feats(train["close"].to_numpy(float), train["high"].to_numpy(float), w["ma"], w["sd"], w["dd"], w["hi"])
    y = my_label(train["open"].to_numpy(float), h)
    keep = ~np.isnan(X).any(axis=1) & ~np.isnan(y)
    X, y = X[keep], y[keep]
    mu, sdv = X.mean(axis=0), X.std(axis=0, ddof=1)
    Z = (X - mu) / sdv
    if kind == "ridge":
        a, b = my_ridge(Z, y, lam)
        return lambda z: a + z @ b, (mu, sdv)
    if kind in ("x1", "x2", "x3", "x4"):
        j = int(kind[1]) - 1
        a, b = my_ridge(Z[:, [j]], y, 0.0)
        return lambda z: a + z[:, [j]] @ b, (mu, sdv)
    rho = np.array([np.corrcoef(Z[:, j], y)[0, 1] for j in range(4)])
    s = Z @ np.sign(rho) / 4
    a, b = my_ridge(s.reshape(-1, 1), y, 0.0)
    return lambda z: a + (z @ np.sign(rho) / 4) * b[0], (mu, sdv)


def my_f81_signal(bars, predict, std, w):
    X = my_feats(bars["close"].to_numpy(float), bars["high"].to_numpy(float), w["ma"], w["sd"], w["dd"], w["hi"])
    mu, sdv = std
    pred = np.full(len(bars), np.nan)
    ok = ~np.isnan(X).any(axis=1)
    if ok.any():
        pred[ok] = predict((X[ok] - mu) / sdv)
    out, cur = [], NAN
    for t, ts_ in enumerate(bars.index):
        if is_cadence(ts_.to_pydatetime()) and not np.isnan(pred[t]):
            cur = 1.0 if pred[t] > 0 else 0.0
        out.append(cur)
    return np.array(out), pred


# ---------------- random data ----------------
def rand_index(rng, start, n):
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    keep = rng.random(n) > rng.choice([0.0, 0.02, 0.1, 0.3])
    if rng.random() < 0.5:                       # one long gap
        a = rng.integers(0, n - 10)
        keep[a:a + rng.integers(1, 12)] = False
    if rng.random() < 0.3:                       # drop every decision bar in a stretch
        cad = intraday.cadence_decision_points(idx)
        a = rng.integers(0, n // 2)
        keep[a:a + 60] &= ~cad[a:a + 60]
    keep[0] = True
    return idx[keep]


def rand_bars(rng, idx, integer=False):
    n = len(idx)
    if integer:
        c = 100 + np.cumsum(rng.integers(-2, 3, n)).astype(float)
        c = np.maximum(c, 5)
        hi, lo = c + rng.integers(0, 2, n), c - rng.integers(0, 2, n)
    else:
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
        hi, lo = c * (1 + rng.random(n) * 0.01), c * (1 - rng.random(n) * 0.01)
    op = np.r_[100.0, c[:-1]]
    hi = np.maximum.reduce([hi, op, c])
    lo = np.minimum.reduce([lo, op, c])
    return pd.DataFrame({"open": op, "high": hi, "low": lo, "close": c, "volume": 1.0, "n_hours": 4}, index=idx)


def rand_prints(rng, first, last):
    t = pd.date_range(first.floor("D"), last, freq="8h", tz="UTC")
    vals = rng.choice([-3, -2, -1, 0, 1, 1, 2, 3, 5], len(t)).astype(float)      # many ties
    keep = rng.random(len(t)) > rng.choice([0.0, 0.03, 0.15])
    off = pd.to_timedelta(rng.integers(-40, 41, len(t)), unit="ms")                # API ms offsets
    s = pd.Series(vals[keep], index=(t + off)[keep])
    return s


def main():
    rng = np.random.default_rng(20261215)
    N = 220
    res = {"f62": [0, 0], "f43": [0, 0], "preflight": [0, 0], "decision_counts": [0, 0], "gates": [0, 0],
           "route": [0, 0], "f81": [0, 0], "f81_pred_maxdiff": 0.0}
    diffs = []
    for k in range(N):
        # ---- F6.2 chain
        start = pd.Timestamp("2022-01-03", tz="UTC") + pd.Timedelta(hours=4 * int(rng.integers(0, 42)))
        idx = rand_index(rng, start, int(rng.integers(60, 400)))
        bars = rand_bars(rng, idx)
        pr = rand_prints(rng, start - pd.Timedelta(days=int(rng.integers(0, 3))),
                         idx[-1] + pd.Timedelta(days=int(rng.integers(-5, 2))))
        if rng.random() < 0.2:
            pr = pr[pr.index > idx[len(idx) // 3]]          # funding starts late
        q = float(rng.choice([10, 25, 40, 50]))
        hold = int(rng.integers(1, 12))
        minp = int(rng.integers(1, 30))
        repo_f = features.bar_funding_signal(pr, idx, "4h")
        joined = features.join_non_candle(bars, repo_f, "fund", bar_size="4h")
        repo_sig = ps.f62_signal(joined, q=q, hold=hold, min_periods=minp, col="fund").to_numpy()
        pd_prints = {t.to_pydatetime().replace(second=0, microsecond=0) + (timedelta(minutes=1) if t.second >= 30 else timedelta(0)): v
                     for t, v in pr.items()}
        mine_f = my_bar_funding(pd_prints, [t.to_pydatetime() for t in idx])
        mine_sig = my_f62(mine_f, q, hold, minp)
        same = np.array_equal(np.asarray(mine_f), repo_f.to_numpy(), equal_nan=True) and \
            np.array_equal(np.asarray(mine_sig), repo_sig, equal_nan=True)
        res["f62"][0 if same else 1] += 1
        if not same:
            diffs.append(("f62", k))

        # ---- preflight_counts on that signal and on a random one
        for sig in (repo_sig, np.where(rng.random(len(idx)) < 0.1, np.nan, rng.integers(0, 2, len(idx)).astype(float))):
            a = idx[int(rng.integers(0, len(idx) // 2))].normalize()
            b = a + pd.Timedelta(days=int(rng.integers(1, 40)))
            r = ps.preflight_counts(pd.Series(sig, index=idx), a, b)
            m = my_preflight(list(sig), list(idx), a, b)
            ok = r == m
            res["preflight"][0 if ok else 1] += 1
            if not ok:
                diffs.append(("preflight", k, r, m))

        # ---- F4.3 (integer prices -> ties on the channel)
        bars_i = rand_bars(rng, idx, integer=True)
        ne, nx = int(rng.integers(1, 25)), int(rng.integers(1, 25))
        r43 = ps.f43_signal(bars_i, n_entry=ne, n_exit=nx).to_numpy()
        m43 = my_f43(list(bars_i["high"]), list(bars_i["low"]), list(bars_i["close"]), ne, nx)
        ok = np.array_equal(r43, np.asarray(m43), equal_nan=True)
        res["f43"][0 if ok else 1] += 1
        if not ok:
            diffs.append(("f43", k))

        # ---- decision_counts
        a = (idx[0] + pd.Timedelta(hours=4 * int(rng.integers(0, 20)))).floor("4h")
        b = a + pd.Timedelta(hours=4 * int(rng.integers(1, 200)))
        if rng.random() < 0.5:
            a, b = a.normalize(), b.normalize() + pd.Timedelta(days=1)
        r = pf.decision_counts(idx, a, b)
        m = my_decision_counts([t.to_pydatetime() for t in idx], a.to_pydatetime(), b.to_pydatetime())
        ok = r == m
        res["decision_counts"][0 if ok else 1] += 1
        if not ok:
            diffs.append(("decision_counts", k, r, m))

        # ---- gates and route
        days = int(rng.choice([729, 730, 731, 1794, 2160, int(rng.integers(1, 3000))]))
        rt_int = int(rng.integers(0, 400))
        dec = int(rng.integers(0, 3000))
        for rt in (rt_int, pf.proxy_round_trips(dec)):
            okb = pf.gate_b(rt, days) == my_gate_b(rt, days)
            okc = pf.gate_c(rt, days) == my_gate_c(rt, days)
            res["gates"][0 if (okb and okc) else 1] += 1
            if not (okb and okc):
                diffs.append(("gates", rt, days))
        nv = int(rng.integers(1, 6))
        rr = {f"v{j}": (bool(rng.random() < 0.6), bool(rng.random() < 0.7)) for j in range(nv)}
        r = pf.card_route(rr)
        m = my_route(rr)
        ok = (r["run_status"], r["route"], r["failed_b"], r["failed_c"]) == m
        res["route"][0 if ok else 1] += 1

        # ---- F8.1 4h (small windows for speed; every 10th case with the card's windows)
        full = (k % 10 == 0)
        w = dict(ma=200, sd=30, dd=200, hi=20) if full else dict(ma=int(rng.integers(3, 25)), sd=int(rng.integers(2, 10)),
                                                                   dd=int(rng.integers(3, 25)), hi=int(rng.integers(2, 10)))
        h = 30 if full else int(rng.integers(1, 12))
        n81 = int(rng.integers(500, 900)) if full else int(rng.integers(120, 400))
        idx81 = rand_index(rng, pd.Timestamp("2023-01-01", tz="UTC") + pd.Timedelta(hours=4 * int(rng.integers(0, 42))), n81)
        b81 = rand_bars(rng, idx81)
        cut = int(len(b81) * rng.uniform(0.5, 0.8))
        train = b81.iloc[:cut]
        kind = rng.choice(["ridge", "x1", "x2", "x3", "x4", "equal"])
        lam = float(rng.choice([0.001, 0.01, 0.1, 1, 10]))
        try:
            if kind == "ridge":
                rule = f81.make_ridge_rule(lam, bar_size="4h", h=h, **w)(train)
            else:
                rule = f81.make_benchmark_rule(kind, bar_size="4h", h=h, **w)(train)
            rsig = rule(b81).to_numpy()
            rpred = rule.predict(b81).to_numpy()
        except ValueError as e:
            res["f81"][0] += 0
            diffs.append(("f81 raised", k, str(e)[:60]))
            continue
        predict, std = my_f81_fit(train, lam, kind, w, h)
        msig, mpred = my_f81_signal(b81, predict, std, w)
        both = ~np.isnan(rpred) & ~np.isnan(mpred)
        md = float(np.max(np.abs(rpred[both] - mpred[both]))) if both.any() else 0.0
        res["f81_pred_maxdiff"] = max(res["f81_pred_maxdiff"], md)
        ok = np.array_equal(np.isnan(rpred), np.isnan(mpred)) and md < 1e-9 and np.array_equal(rsig, msig, equal_nan=True)
        res["f81"][0 if ok else 1] += 1
        if not ok:
            diffs.append(("f81", k, kind, md))
    print("cases per family (equal, different):", res)
    print("differences:", diffs[:20])


if __name__ == "__main__":
    main()
```

### future.py

```python
"""Reviewer R3 look-ahead test: change the shape of the data after a cut and check that nothing at or before
the cut moves (signals, forecasts, fit, counts). Synthetic data only. python -I future.py <repo_root>"""
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, sys.argv[1])
from src import features, intraday  # noqa: E402
from src import phase5_signals as ps  # noqa: E402
from src import phase6_preflight as pf  # noqa: E402
from src import f81_ridge as f81  # noqa: E402

warnings.simplefilter("ignore")
rng = np.random.default_rng(7)


def mk_idx(n, start="2022-03-06"):
    idx = pd.date_range(start, periods=n, freq="4h", tz="UTC")
    keep = rng.random(n) > 0.05
    keep[0] = True
    return idx[keep]


def mk_bars(idx, scale=1.0, seed=None):
    r = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(r.normal(0, 0.01 * scale, len(idx))))
    op = np.r_[100.0, c[:-1]]
    hi = np.maximum(op, c) * (1 + r.random(len(idx)) * 0.005)
    lo = np.minimum(op, c) * (1 - r.random(len(idx)) * 0.005)
    return pd.DataFrame({"open": op, "high": hi, "low": lo, "close": c, "volume": 1.0, "n_hours": 4}, index=idx)


def reshape_after(bars, t):
    """Replace every bar opening after t by a different path (other level, trend and volatility)."""
    b = bars.copy()
    m = b.index > t
    k = int(m.sum())
    if k:
        f = np.exp(np.cumsum(rng.normal(0.02, 0.05, k)))
        for col in ("open", "high", "low", "close"):
            b.loc[m, col] = b.loc[m, col].to_numpy() * f * rng.uniform(0.3, 3)
        b.loc[m, "high"] = b.loc[m, ["open", "high", "low", "close"]].max(axis=1)
        b.loc[m, "low"] = b.loc[m, ["open", "high", "low", "close"]].min(axis=1)
    return b


fails, checks = [], 0
for case in range(60):
    idx = mk_idx(int(rng.integers(250, 600)))
    bars = mk_bars(idx, seed=case)
    prints = pd.Series(rng.choice([-2, -1, 0, 1, 2, 4], size=400).astype(float),
                       index=pd.date_range(idx[0].normalize(), periods=400, freq="8h", tz="UTC"))
    prints = prints[prints.index <= idx[-1] + pd.Timedelta(hours=4)]
    for _ in range(5):
        i = int(rng.integers(30, len(idx) - 5))
        t = idx[i]
        close_t = t + pd.Timedelta(hours=4)
        # F6.2 chain: prints at or after the close of bar t (the one AT the close included) and bars after t changed
        p2 = prints.copy()
        p2[p2.index >= close_t] = rng.choice([-50.0, 50.0], size=int((p2.index >= close_t).sum()))
        b2 = reshape_after(bars, t)
        s1 = ps.f62_signal(features.join_non_candle(bars, features.bar_funding_signal(prints, idx, "4h"), "f",
                                                    bar_size="4h"), q=20, hold=5, min_periods=10, col="f")
        s2 = ps.f62_signal(features.join_non_candle(b2, features.bar_funding_signal(p2, idx, "4h"), "f",
                                                    bar_size="4h"), q=20, hold=5, min_periods=10, col="f")
        checks += 1
        if not np.array_equal(s1.loc[:t].to_numpy(), s2.loc[:t].to_numpy(), equal_nan=True):
            fails.append(("f62", case, t))
        # F4.3
        for ne, nx in ((20, 10), (55, 20)):
            a1 = ps.f43_signal(bars, n_entry=ne, n_exit=nx)
            a2 = ps.f43_signal(b2, n_entry=ne, n_exit=nx)
            checks += 1
            if not np.array_equal(a1.loc[:t].to_numpy(), a2.loc[:t].to_numpy(), equal_nan=True):
                fails.append(("f43", case, t))
        # F8.1-4h: fit on bars before a cut, then reshape after t (t after the cut and before it)
        cut = int(len(idx) * 0.6)
        train = bars.iloc[:cut]
        w = dict(ma=20, sd=6, dd=20, hi=5, h=6)
        for mk in (f81.make_ridge_rule(0.1, bar_size="4h", **w), f81.make_benchmark_rule("equal", bar_size="4h", **w)):
            rule = mk(train)
            rule_b = mk(reshape_after(bars, idx[cut - 1]).iloc[:cut])    # training bars identical -> same fit
            checks += 2
            if not (np.allclose(rule.fit["intercept"], rule_b.fit["intercept"]) and
                    np.allclose(np.ravel(rule.fit["coef"]), np.ravel(rule_b.fit["coef"]))):
                fails.append(("f81 fit", case))
            r1, r2 = rule(bars), rule(b2)
            if not np.array_equal(r1.loc[:t].to_numpy(), r2.loc[:t].to_numpy(), equal_nan=True):
                fails.append(("f81 signal", case, t))
        # counts: bars after `end` added or removed do not move decision_counts / preflight_counts
        end = (t + pd.Timedelta(days=1)).normalize()
        start = idx[0].normalize() + pd.Timedelta(days=2)
        if start < end:
            idx_b = idx[idx < end].append(pd.date_range(end, periods=30, freq="4h", tz="UTC")[rng.random(30) > 0.5])
            checks += 2
            if pf.decision_counts(idx, start, end) != pf.decision_counts(idx_b, start, end):
                fails.append(("decision_counts", case, end))
            s = ps.f43_signal(bars, n_entry=20, n_exit=10)
            s_b = ps.f43_signal(reshape_after(bars, end - pd.Timedelta(hours=4)), n_entry=20, n_exit=10)
            if ps.preflight_counts(s, start, end) != ps.preflight_counts(s_b, start, end):
                fails.append(("preflight_counts", case, end))
print(f"checks {checks}, failures {len(fails)}", fails[:10])

# The funding print exactly at a bar's close must not enter that bar (I7, C12); the print just before must.
idx = pd.date_range("2024-01-01", periods=12, freq="4h", tz="UTC")
pr = pd.Series(1.0, index=pd.date_range("2023-12-31", periods=12, freq="8h", tz="UTC"))
base = features.bar_funding_signal(pr, idx, "4h")
pr2 = pr.copy()
pr2[pd.Timestamp("2024-01-01 08:00", tz="UTC")] = 100.0
moved = features.bar_funding_signal(pr2, idx, "4h")
print("bars whose funding moved when the 08:00 print changed:", list(idx[(base != moved).to_numpy()].strftime("%H:%M")))
```

### nbrun.py

```python
"""Run a copy of notebooks/31_33_phase6_preflight.ipynb on INVENTED files (reviewer R3). Only the data paths,
the expected sha256 and the check of the decisions file are redirected to the invented files; every other line of
every code cell runs as written. python -I nbrun.py <repo_root> <scenario> <workdir>
Scenarios: normal | late_funding (S6) | row_after_window (S16)."""
import contextlib
import hashlib
import io
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

repo, scenario, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
sys.path.insert(0, str(repo))
from src.data.funding import funding_cache_path  # noqa: E402
from src.data.ohlcv import cache_path  # noqa: E402

rng = np.random.default_rng(31)
d27, d16 = work / scenario / "27", work / scenario / "16"
d27.mkdir(parents=True, exist_ok=True)
d16.mkdir(parents=True, exist_ok=True)

# invented 1h spot klines, development window only (2017-08-17 04:00 .. 2025-11-30 23:00), with missing hours
h = pd.date_range("2017-08-17 04:00", "2025-11-30 23:00", freq="1h", tz="UTC")
keep = rng.random(len(h)) > 0.002
keep[:8] = True
for a in rng.integers(0, len(h) - 40, 12):                       # some long outages
    keep[a:a + rng.integers(2, 30)] = False
h = h[keep]
c = 4000 * np.exp(np.cumsum(rng.normal(0, 0.006, len(h))))
o = np.r_[4000.0, c[:-1]]
h1 = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.002, "low": np.minimum(o, c) * 0.998, "close": c,
                   "volume": 1.0}, index=h)
h1.index.name = "time"
if scenario == "row_after_window":
    extra = pd.DataFrame(h1.iloc[[-1]].to_numpy(), columns=h1.columns,
                         index=pd.DatetimeIndex([pd.Timestamp("2025-12-01 00:00", tz="UTC")], name="time"))
    h1 = pd.concat([h1, extra])
p1h = cache_path(d27, "binance", "BTC/USDT", "1h", "dev_20170817_20251130")
h1.to_parquet(p1h)
p1h.with_suffix(".info.json").write_text(json.dumps({"invented": True}))

# invented funding prints (8 h, ms offsets, some missing)
first = "2019-09-10 08:00" if scenario != "late_funding" else "2021-06-01 00:00"
t = pd.date_range(first, "2025-11-30 16:00", freq="8h", tz="UTC")
t = t[rng.random(len(t)) > 0.003]
ms = np.asarray((t - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1), dtype="int64") + rng.integers(-40, 41, len(t))
f = pd.DataFrame({"funding_time_ms": ms.astype("int64"), "funding_rate": rng.normal(1e-4, 2e-4, len(t)),
                  "funding_rate_str": "x", "mark_price": np.nan, "rate_type": "Regular", "symbol": "BTCUSDT"})
f.index = pd.to_datetime(f["funding_time_ms"], unit="ms", utc=True)
f.index.name = "funding_time_utc"
pf_ = funding_cache_path(d16, "binanceusdm", "BTCUSDT", "2019-09-08_2025-11-30")
f.to_parquet(pf_)
start_ms = int(pd.Timestamp("2019-09-08", tz="UTC").timestamp() * 1000)
end_ms = int(pd.Timestamp("2025-12-01", tz="UTC").timestamp() * 1000)
pf_.with_suffix(".info.json").write_text(json.dumps({"start_ms": start_ms, "end_ms": end_ms}))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


nb = json.loads((repo / "notebooks" / "31_33_phase6_preflight.ipynb").read_text(encoding="utf-8"))
cells = [("".join(cl["source"])) for cl in nb["cells"] if cl["cell_type"] == "code"]
assert all(cl["outputs"] == [] and cl["execution_count"] is None for cl in nb["cells"] if cl["cell_type"] == "code")
subs = [
    ('DATA_27 = REPO_ROOT / "data" / "27_phase6_m1_audit_4h"', f'DATA_27 = Path({str(d27)!r})'),
    ('DATA_16 = REPO_ROOT / "data" / "16_btc_statistical_tour"', f'DATA_16 = Path({str(d16)!r})'),
    ('"f84a0ccc3d85094f2321b50ecaad338dfcb9e054c6a65316c17ea7104643989e"', repr(sha(p1h))),
    ('"ca0157f6e20a194de6a9938404bd9afe59eb367c135906711bf78ca46e6d0a3b"', repr(sha(pf_))),
    ('assert all(h in decisions_text for h in EXPECTED_SHA.values()), "the expected hashes are not those of section 2"',
     'pass  # R3 copy: invented files'),
    ("Path(path).relative_to(REPO_ROOT).as_posix()", "Path(path).name"),
]
src0 = cells[0]
for a, b in subs:
    assert a in src0 or a in cells[1], a
    src0 = src0.replace(a, b)
cells[0] = src0
cells[1] = cells[1].replace(subs[5][0], subs[5][1])
ns = {"__name__": "__main__"}
import os  # noqa: E402
os.chdir(repo)                       # REPO_ROOT detection, git rev-parse (read-only)
buf = io.StringIO()
status = "completed"
for k, code in enumerate(cells):
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, f"cell{k}", "exec"), ns)
    except Exception as e:  # noqa: BLE001
        status = f"stopped in code cell {k}: {type(e).__name__}: {str(e)[:200]}"
        break
print(f"=== scenario {scenario}: {status}")
print(buf.getvalue())
```

### calls.py

```python
"""Reviewer R3: run the code calls written in cards 31-33 (sections 4, 5, 5c) on INVENTED data, n_reps=20.
python -I calls.py <repo_root> <card>"""
import sys
import time
import traceback
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, sys.argv[1])
card = int(sys.argv[2])
sys.stdout.reconfigure(encoding="utf-8")
warnings.simplefilter("ignore")
from src import f81_ridge as f81  # noqa: E402
from src import features, intraday, report, verdict  # noqa: E402
from src import phase5_signals as ps  # noqa: E402
from src.search import Variant  # noqa: E402

rng = np.random.default_rng(card)
idx = pd.date_range("2017-08-17 04:00", "2025-11-30 20:00", freq="4h", tz="UTC")
keep = rng.random(len(idx)) > 0.003
keep[0] = True
idx = idx[keep]
c = 4000 * np.exp(np.cumsum(rng.normal(0.0002, 0.012, len(idx))))
o = np.r_[4000.0, c[:-1]]
bars = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.003, "low": np.minimum(o, c) * 0.997, "close": c,
                     "volume": 1.0, "n_hours": 4}, index=idx)
g = bars.groupby(bars.index.normalize())
daily_bars = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                           "close": g["close"].last(), "volume": g["volume"].sum()})
daily_bars = daily_bars[daily_bars.index <= pd.Timestamp("2025-11-30", tz="UTC")]
t0 = time.time()


def show(name, fn):
    try:
        out = fn()
        print(f"[OK] {name}")
        return out
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] {name}: {type(e).__name__}: {str(e)[:300]}")
        return None


if card == 31:
    t = pd.date_range("2019-09-10 08:00", "2025-11-30 16:00", freq="8h", tz="UTC")
    t = t[rng.random(len(t)) > 0.002]
    rates = pd.Series(rng.normal(1e-4, 2e-4, len(t)), index=t)
    fund = features.bar_funding_signal(rates, bars.index, "4h")
    bars = features.join_non_candle(bars, fund, "funding_3_prints", bar_size="4h")
    print("missing_value_counts whole / window:", features.missing_value_counts(bars["funding_3_prints"]),
          features.missing_value_counts(bars["funding_3_prints"], pd.Timestamp("2021-01-01", tz="UTC"),
                                        pd.Timestamp("2025-11-30", tz="UTC")))
    variants = [Variant(f"f62_h{h}", rule=lambda b, h=h: ps.f62_signal(b, q=10, hold=h, min_periods=180,
                                                                      col="funding_3_prints"),
                        decision_points=intraday.EVERY_BAR)
                for h in (10, 30)]
    rep = show("card 31 build_search_report (n_reps=20)", lambda: report.build_search_report(
        bars, variants,
        test_periods=[("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"), ("2023-01-01", "2024-01-01"),
                      ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
        train_start="2020-04-01", seeds=[31, 131, 231, 331, 431], n_trials_after=35, counter_is_floor=True,
        purge_days=21, rolling_years=2, sharpe_threshold=0.742, dsr_threshold=0.95, percentile_threshold=95,
        n_reps=20, bar_size="4h", daily_bars=daily_bars))
    thr = 0.742
elif card == 33:
    variants = [Variant(name, rule=lambda b, e=e, x=x: ps.f43_signal(b, n_entry=e, n_exit=x),
                        decision_points=intraday.EVERY_BAR)
                for name, (e, x) in (("donchian_20_10", (20, 10)), ("donchian_55_20", (55, 20)))]
    N_AFTER = 35
    rep = show("card 33 build_search_report (n_reps=20)", lambda: report.build_search_report(
        bars, variants,
        test_periods=[("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                      ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")],
        train_start="2018-01-01", seeds=[33, 133, 233, 333, 433],
        n_trials_after=N_AFTER,
        counter_is_floor=True, purge_days=21, rolling_years=2, sharpe_threshold=0.676, dsr_threshold=0.95,
        percentile_threshold=95, n_reps=20, bar_size="4h", daily_bars=daily_bars))
    thr = 0.676
else:
    CADENCE = intraday.cadence_decision_points
    TEST_PERIODS = [("2020-01-01", "2021-01-01"), ("2021-01-01", "2022-01-01"), ("2022-01-01", "2023-01-01"),
                    ("2023-01-01", "2024-01-01"), ("2024-01-01", "2025-01-01"), ("2025-01-01", "2025-12-01")]
    variants = [Variant(f"ridge_l{lam:g}", make_rule=f81.make_ridge_rule(lam, bar_size="4h"), decision_points=CADENCE)
                for lam in (0.001, 0.01, 0.1, 1, 10)]
    benchmarks = [Variant(name, make_rule=f81.make_benchmark_rule(kind, bar_size="4h"), decision_points=CADENCE)
                  for name, kind in (("B1_dist_ma200", "x1"), ("B2_sigma30", "x2"), ("B3_drawdown200", "x3"),
                                     ("B4_dist_high20", "x4"), ("B5_equal_weights", "equal"))]
    print("variant names:", [v.name for v in variants])
    N_AFTER = 43
    rep = show("card 32 build_search_report (n_reps=20)", lambda: report.build_search_report(
        bars, variants, test_periods=TEST_PERIODS, train_start="2018-04-01", seeds=[32, 132, 232, 332, 432],
        n_trials_after=N_AFTER,
        counter_is_floor=True, purge_days=31, label_horizon_bars=31, rolling_years=2, sharpe_threshold=0.676,
        dsr_threshold=0.95, percentile_threshold=95, n_reps=20, bar_size="4h", daily_bars=daily_bars))
    show("card 32: label_horizon_days and label_horizon_bars together raise",
         lambda: (_ for _ in ()).throw(AssertionError("did not raise")) if report.build_search_report is None else
         __import__("src.search", fromlist=["x"]).label_horizon_in_days(6, 31, "4h"))
    bench = show("card 32 benchmark_oos", lambda: f81.benchmark_oos(
        bars, benchmarks, TEST_PERIODS, train_start="2018-04-01", purge_days=31,
        label_horizon_days=intraday.bars_to_days(31, "4h"), bar_size="4h"))
    iv = show("card 32 criterion_iv", lambda: f81.criterion_iv(rep, bench))
    print("   (iv):", iv)
    if bench is not None:
        print(bench["table"])
    thr = 0.676
if rep is not None:
    print("window:", rep.window, "| N5:", rep.n5)
    print("settings bar_size / n_trials_after / purge:", rep.settings.get("bar_size"), rep.settings.get("n_trials_after"),
          rep.settings.get("purge_days"), rep.settings.get("label_horizon_days"))
    print("search keys:", list(rep.search.keys()) if isinstance(rep.search, dict) else None)
    cr = show("criteria_from_report as written", lambda: verdict.criteria_from_report(
        rep, sharpe_threshold=thr, dsr_threshold=0.95, percentile_threshold=95, percentile_source="max of N, main"))
    crit = list(cr) + ([iv] if card == 32 and iv is not None else [])
    v = show("verdict.verdict", lambda: verdict.verdict(crit, n5=rep.n5, mixed=rep.base["mixed"]["mixed"]))
    print("   verdict:", v)
    nf = {31: 35, 32: 43, 33: 35}[card]
    show("phase_label as written in card section 5: verdict.phase_label(**verdict.phase_label_inputs(rep, bars, n_final=N_final))",
         lambda: verdict.phase_label(**verdict.phase_label_inputs(rep, bars, n_final=nf)))
    show("phase_label as notebook 26 calls it (run_status=RUN, verdict=v)",
         lambda: print("   ", verdict.phase_label(run_status=verdict.RUN, verdict=v,
                                                   **verdict.phase_label_inputs(rep, bars, n_final=nf + 12, n_reps=20))))
print(f"elapsed {time.time() - t0:.0f} s")
```

### nbgrep.py

```python
import json,sys,glob,re
pat=re.compile(sys.argv[1],re.I)
for f in sorted(glob.glob('notebooks/*.ipynb')):
    nb=json.load(open(f,encoding='utf-8'))
    hits=0
    for i,c in enumerate(nb['cells']):
        if c['cell_type']!='code': continue
        src=''.join(c['source'])
        for line in src.splitlines():
            if pat.search(line):
                hits+=1
                if hits<=int(sys.argv[2]): print(f"{f}[{i}]: {line.strip()[:150]}")
    if hits: print(f"== {f}: {hits} hits")
```

### nbdump.py

```python
import json,sys
sys.stdout.reconfigure(encoding='utf-8')
nb=json.load(open(sys.argv[1],encoding='utf-8'))
lo,hi=int(sys.argv[2]),int(sys.argv[3]); n=int(sys.argv[4]) if len(sys.argv)>4 else 2500
for i,c in enumerate(nb['cells'][lo:hi],start=lo):
    src=''.join(c['source'])
    print(f"--- cell {i} {c['cell_type']}\n{src[:n]}")
    if c['cell_type']=='code':
        for o in c.get('outputs',[]):
            t=o.get('text') or o.get('data',{}).get('text/plain')
            if t: print('OUT:', ''.join(t)[:n])
```

---

Este informe completo, con los scripts, quedó guardado, como pide CLAUDE.md, en: `C:\Users\Ivan Alejandro\Downloads\review-r3-cards-31-33-f6.md`