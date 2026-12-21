# Revisión independiente R1: protocolo v1.3, plan de la Fase 7 y lista sellada

Revisé en modo de solo lectura: `git diff --no-index` de los 5 archivos contra el repo en `39bafc3`, el protocolo v1.3 completo, `phase-7-plan.md` y `phase-7-sealed-list.md`. También leí el contexto pedido: CLAUDE.md, el protocolo v1.2, phase-5-plan (D4–D6, D10), phase-6-plan y la AM13, phase-6-summary, el contador, el registro del holdout, las fichas 24, 26, 27, 32, 33 y 35, el catálogo (F4.4, F7.1 y F7.5), `src/verdict.py`, `src/report.py` (DSR, percentiles, `round_trips`, `min_sample_check`, `sharpe_ex_best_year`) y `docs/backtester.md` §9. No abrí `data/`, no corrí notebooks ni la suite. Hice dos cálculos cortos sin datos de mercado: el DSR con `src.metrics` y una derivación del "mixed". Marco [C] lo comprobado y [S] lo que solo sospecho.

## Tabla de hallazgos

| # | Severidad | Archivo:línea | Problema |
|---|---|---|---|
| 1 | Alta | protocolo:775-780; holdout-log:25-31; plan:44 | La excepción de la regla 8 y la fecha de apertura no tienen plazo, así que se pueden decidir viendo en vivo cómo se mueve el mercado durante el holdout. |
| 2 | Alta | plan:51, 60, 85 | P, tal como está escrita (pct_max_N con N = 69 y el motor actual), no cabe en el presupuesto de horas; los atajos necesarios no están fijados antes de P. |
| 3 | Media | plan:51-63 | Faltan entradas de P: criterios del veredicto, benchmark del "mixed", colas, cómo se mete el edge, costos/rotación, barra, método del intervalo. |
| 4 | Media | plan:51-59 | P mide la potencia de una regla fija, no lo que cambia con más intentos; no sirve tal cual para decidir 1, 2 o 4. |
| 5 | Media | plan:40; phase-5-plan D10 | "Not mixed" se mide contra "el benchmark de la ficha", que la ficha elige. Con buy & hold, una regla de rango con poca exposición casi nunca llega a "indications". |
| 6 | Media | protocolo:495-496 | La 5.2.e(b) sigue diciendo carry "≥ 1" antes del primer experimento; con v1.3 es ≥ 2, y además contradice "current values … never here". |
| 7 | Media | plan:69-73, 77; lista:9, 18 | La prueba de cobertura es una tautología aritmética. "Salir" solo equivale a cubrir con h = 1. La rama "stop, owner decides" no tiene salida válida. |
| 8 | Media | plan:18-21; lista:19 | Faltan parientes ya vistos: x3/x4 (B3/B4 de las fichas 26, 32 y 35), VR 0.881, la familia F4.4 del catálogo y la ficha 36. El "mejor Sharpe 1.131" está acotado sin decirlo (la ficha 26 tuvo 1.169). |
| 9 | Media | lista:9-20; plan:37 | H1 deja libres la definición de soporte/resistencia, las longitudes, "cerca", el filtro de rango, la barra y el benchmark del mixed, y hay resultados vistos que pueden orientarlas. |
| 10 | Media | protocolo:436-438 | "Parameters may come from figures already written" no tiene límite: un notebook descriptivo con datos reales (0 intentos) más un estudio sintético calibrado meten información real sin pagar. |
| 11 | Media | protocolo:189-193, 418 | La definición de resize tiene huecos: no hay tolerancia de "cero"; se puede tocar cero una barra; las dos patas no están cubiertas; tampoco el hit rate; la compuerta (c) no ve los resizes. |
| 12 | Media | lista:26; plan:25 | Volatility targeting sobre buy & hold queda como "candidata para la próxima lista", pero con v1.3 nunca podrá alcanzar N5 con datos reales. |
| 13 | Media | protocolo:775-777 | La regla 8 abre para una "frozen rule" (una variante), pero la etiqueta es de la ficha (búsqueda walk-forward). No dice qué variante hereda la etiqueta ni con qué N vale al abrir. |
| 14 | Baja | protocolo:491-492, 511-518, 873 | Hay flujos que se pueden rodear con un contador nuevo: coberturas cruzadas BTC/ETH, BTC/EUR, ETF/futuros fechados (Fase 8). "Instrument … does not open a counter" choca con el contador propio del carry. Un contador nuevo no hereda los meta-intentos. |
| 15 | Baja | protocolo:517 | Por no recalcular, el carry queda 1 intento por debajo de lo que daría su propia 5.2.f (3 en vez de 2): ligeramente más fácil. |
| 16 | Baja | plan:61 | "Si se encuentra un error de código después de P" no define qué cuenta como error: permite recalcular P cuando cae cerca de un umbral. |
| 17 | Baja | plan:10, 19, 32 | No se define qué hacen M2 y M6 (relación pasos M ↔ bloques). §1 omite M4. "1.5 in TC4" está en realidad en §4. |
| 18 | Baja | trial-counter:6-7, 9, 32; protocolo:883, 494 | Quedan nombres viejos ("Binance ETHUSDT spot", "BTCUSDT … carry", "Dataset = … + frequency") frente al I9 v1.3 por activo. |
| 19 | Baja | plan:38 | TC7 no tiene compuerta de datos (a) ni cita la auditoría de la barra elegida. |

## Detalle por hallazgo

### 1 (Alta). La excepción y la fecha de apertura se pueden elegir viendo el holdout en vivo [C en el texto, S en el efecto]

Evidencia: "unless the owner writes an **exception for that one rule**, with its reason, in `experiments/holdout-log.md`, committed **before** that rule is run on any data after 2025-11-30." La regla 2 solo dice "**not before 2027-12-01**". El plan, TC13: "the holdout is closed to it unless the owner writes an exception first". Y phase-6-summary, bloque 5: "opening the holdout is decided later".

Por qué importa: el único límite es "antes de correrla con datos posteriores a 2025-11-30". El dueño vive el holdout en tiempo real: hoy, 2026-12-21, ya pasaron 3 semanas de holdout. Ejemplo: en 2027-12 BTC tuvo un año de tendencia fuerte, que es justo el régimen donde gana un Donchian. El dueño escribe la excepción para la ficha 33 ese mes, sin haberla corrido. Lo mismo vale para el momento de abrir, que no tiene máximo (es una forma de detenerse cuando conviene). La regla 8 sí bloquea que se mire el resultado, pero no que se elija con conocimiento del mercado.

Arreglo mínimo:
- La excepción solo se puede escribir en el mismo commit que congela la regla (para la ficha 33, en M5). Después de eso no se admite ninguna.
- La ficha congelada fija de antemano la fecha de apertura (por ejemplo, "2027-12-01 exactamente").
- Las dos copias de la regla deben dar esa misma redacción.

### 2 (Alta). P no es ejecutable con el motor actual dentro del presupuesto [C en los tiempos, S en el total]

Evidencia: P usa "the unchanged rules of TC9", que incluyen `pct_max_N`. En el código, `_pct_max_n` llama a `rp.random_sharpes(..., n_strategies=int(n), n_reps=st["n_reps"])`. `docs/backtester.md:342`: "`report.random_sharpes`, N = 34 | … | 711.9 s (DERIVED …)" para 1,000 repeticiones. El plan, §8: "15–23 h".

Por qué importa: con N = 69 son unas 69,000 corridas de unos 16 ms por réplica, es decir, ~18–24 min por réplica de Monte Carlo. Para que el intervalo del 95 % se aleje de 50 % ±3.5 pp hacen falta ~800 réplicas, unas 240–320 h. M1 tendrá que recortar algo (n_reps interno, un nulo compartido, una aproximación analítica), y cada recorte cambia P. El plan pide fijar "the seed and the number of repetitions" antes de P, pero no las repeticiones internas del benchmark aleatorio ni el atajo. Si se decide sobre la marcha, se decide viendo P parcial.

Arreglo mínimo: añadir a §4 que M1 fija y commitea, antes de cualquier P, el número de réplicas externas, el n_reps interno de max-of-N, el método aproximado (si lo hay) con una prueba que lo compare con el método exacto en un caso pequeño, y el método del intervalo (Wilson o normal).

### 3 (Media). Entradas de P sin fijar [C]

Evidencia: "M1 writes and commits **one reference market** (volatility, drift, number of trades, exposure, and how the strategy moves with buy and hold), the seed and the number of repetitions".

Qué falta:
- `phase_label` exige un objeto `Verdict` ("a run model needs its verdict"). "Pass" exige "confirmed", que depende de los criterios (i)–(iii) de una ficha que todavía no existe (M3 va después de M0b).
- El benchmark del "mixed" (hallazgo 5).
- Asimetría, curtosis y agrupamiento de la volatilidad. La curtosis entra en el SE del DSR: con colas de BTC el umbral sube por encima del cálculo normal.
- Cómo se mete el edge: en el tiempo de las rachas, o con un drift distinto dentro de mercado. Esto decide cuánto pierde la regla contra el barajado de rachas.
- Costos: si "net 1.5" es antes o después de la rotación supuesta, y cómo entra costs ×2.
- Barra 1d o 4h.
- Volatilidad y drift: "figures already written" no cita cuáles. La volatilidad de buy & hold de la ventana TC5 no aparece escrita como tal; yo la derivé en 0.61 a partir de Sharpe 1.007 y 12,595 USDT.

Ejemplo: con colas normales, mi cálculo da que "indications" (DSR ≥ 0.80) exige un Sharpe ≈ 1.34 con N = 69 (0.798 a 1.33). Con curtosis cruda de 10 el umbral sube y P baja varios puntos, lo que puede cambiar el presupuesto.

Arreglo: listar en §4 estas entradas como parte del "reference market" que se commitea antes de P.

### 4 (Media). P no mide lo que decide los intentos [C en la lógica]

Evidencia: "P is measured for **one fixed rule** (no search among variants)". La tabla asigna 4, 2 o 1 intentos según P.

Por qué importa: más intentos cambian otras cosas, y P no mide ninguna:
- el DSR pasa a ser el mínimo de V(a) y V(b) (`search_dsr_block`);
- la Sharpe fuera de muestra se degrada por la selección walk-forward (la ficha 33 eligió `donchian_20_10` en un fold de la ventana móvil);
- sube la tasa de falsos positivos de una búsqueda de 4 (M1 solo reporta la de una regla fija).

El efecto de N es casi nulo: SR0 pasa de 0.978 (N = 65) a 0.987 (N = 69), según mi cálculo. P sirve como "¿vale la pena la ficha?", no como "¿cuántas variantes?". Dejaría de servir si la ficha real tiene poca exposición, pocos trades (cerca de 30), sesgo negativo (comprar en el soporte pierde en los desplomes), si es a 4h, o si es una búsqueda.

Arreglo: o se declara que la tabla es una política (no una medición), o M1 mide también P_search(k) para k = 1, 2, 4 con walk-forward y la tasa de nulos aceptados con k variantes.

### 5 (Media). El "mixed" es una barrera oculta y su benchmark no está fijado [C en el texto; DERIVED en los números]

Evidencia:
- phase-5-plan D10: "whether it is 'mixed' against the fact sheet's benchmark".
- Protocolo 8.4.b: "Compare the strategy with the benchmark named in the hypothesis (buy & hold if none)".
- TC9 no lo fija.

Cálculo (DERIVED, volatilidad constante dentro y fuera de mercado): buy & hold en TC5 da 12,595 USDT y Sharpe 1.007, lo que implica σ ≈ 0.61. Para no quedar "mixed", una regla long/flat necesita una exposición de al menos 27 % con Sharpe 1.5, 38 % con 1.33 y 62 % con 1.131. Comprobación: la ficha 33, con 37.5 % de exposición y Sharpe 1.131, salió "mixed".

Por qué importa: una regla de rango típica (poco tiempo en mercado) se queda en "nothing" aunque tenga edge. Además, la ficha podría nombrar como benchmark del mixed a SMA(20) y esquivar la barrera.

Arreglo: TC9 debe decir "mixed against buy & hold". P debe usar una exposición realista y reportar P por exposición.

### 6 (Media). Texto viejo falso en la 5.2.e(b) [C]

Evidencia (línea 495): "Counter before its first experiment = **≥ 1** (a floor: …)". El contador v1.3 dice: "BTCUSDT delta-neutral carry ≥ 2 (still before its first experiment)". Y la 5.2 v1.3 dice: "Current values are written only in the running record … never here."

Arreglo: "Counter opened at ≥ 1 (v1.1); current value in `experiments/trial-counter.md`." Etiquetar también como histórico el ejemplo "N = 5 → SR0 ≈ 0.58".

### 7 (Media). La regla de cobertura (§5) [C]

Evidencia: "By the arithmetic the two should match", "The range card **exits** instead of hedging", "**Any larger difference:** stop. The owner decides". El §6 deja fuera "short positions, two legs and fractional size". La lista sellada fija: "Binance spot BTCUSDT, long or flat, 1x".

Por qué importa:
1. Sin costos ni funding, el resultado está decidido de antemano: la única rama que se puede alcanzar es "salir", así que M2 no aporta información.
2. Cubrir con h = 0.5 equivale a tener 0.5, no 0. "Salir" cambia la regla del dueño salvo con h = 1. Hay que decirlo así, no "the hedge is the same as holding less" → "exits".
3. Si saliera una diferencia, el dueño no tendría opción válida: la lista sellada ya fija long/flat y el plan excluye las dos patas.
4. Con costos, cubrir paga en dos patas: es estrictamente peor, y la comparación lo oculta.

Arreglo: escribir en el plan y en la lista que H1 se prueba como long/flat (exposición 0 o 1) porque el motor es binario. M2 queda como demostración, no como compuerta. Si aparece una diferencia, se trata como bug.

### 8 (Media). Parientes y números de §2 [C]

Números comprobados:
- 1.131 es el máximo de 31–33 y 35 (variantes: 0.685/0.757, 0.410–0.634, 1.069/1.131, 0.854–0.932; benchmarks B, máximo 0.967).
- "≈ 1.65" está bien: mi cálculo da DSR 0.949 a 1.65 con N = 64.
- 2,160 retornos está bien (2,161 días, del 2020-01-01 al 2025-11-30).
- 4.4 veces está bien (230.875 / 53 = 4.36; ficha 26: 38/22 = 1.7; ficha 35: 38/25 = 1.5).
- Contadores 64/12/1 → 65/13/2 correctos.
- Notebook 11: σ_target = 0.20 × la mediana de σ30 de toda la muestra.

Lo que falta:
- (a) Las features de F8.1 `x3 drawdown200 = close_t / max(close_{t−199…t}) − 1` y `x4 dist_high20 = close_t / max(high_{t−19…t}) − 1`, que son distancia a niveles pasados. Como benchmarks reajustados se vieron sus Sharpe: ficha 26 B3 0.985 y B4 1.062; ficha 32 0.967 y 0.606; ficha 35 0.928 y 0.908.
- (b) VR 0.881 del notebook 16, que el catálogo F4.4 llama "the VR hint": reversión intradía, relevante si se elige 4h.
- (c) El catálogo F4.4 tiene la misma razón económica que H1 ("Liquidity provision to forced/impatient sellers. Who loses: the seller in a hurry") y dice "RSI/Bollinger/z = variants of the same model". H1 podría ser una variante de F4.4.
- (d) Ficha 36: conteos 33/18 vistos; la pata BTC es la regla de la ficha 27.
- (e) La salida de H1 "on a break of the support" es la del canal de salida Donchian.
- (f) El mejor Sharpe 1d visto es 1.169 (ficha 26), por encima de 1.131.
- (g) Notebook 11 usó retornos reales remuestreados (según v1.3, no sintéticos), y el catálogo resume que se vio esto: "volatility targeting lowers DD by ~0.6 pp only with σ streaks, hurts without them, reacts late".

Arreglo: añadir (a)–(g) en el §2 del plan y en "Relatives already seen" de la lista.

### 9 (Media). Libertad que queda en H1 [C en el texto, S en el sesgo]

Evidencia: "One definition of support and resistance. The variants change parameters, not the idea." "The exact rule is written in the card (M3)". TC6: "chosen in M3 … with a reason that uses no data".

Qué sigue libre:
- la familia de definición: mínimo/máximo móvil, pivotes, Donchian, Bollinger;
- las longitudes, que pueden repetir 20/55 de las fichas vistas;
- el umbral de "near";
- el filtro de "range" (ancho del canal, número de toques);
- la barra (se sabe que a 4h la ficha 33 fue la mejor, y el VR < 1 es intradía);
- los criterios del veredicto y el benchmark del mixed;
- si se gasta un intento en un benchmark reajustado.

Arreglo antes de sellar: fijar ahora la familia (por ejemplo, soporte = mínimo de los lows de L barras cerradas y resistencia = máximo de los highs), la rejilla de L declarada (o prohibir 20/55, o justificarlos), la barra y "mixed contra buy & hold".

### 10 (Media). La regla de datos sintéticos deja una vía de entrada de datos reales [C en el texto]

Evidencia: "Parameters may come from figures already written in this repository, cited."

Ejemplo: un notebook descriptivo nuevo con datos reales (0 intentos según la 5.1, porque no califica ninguna regla) escribe los retornos anuales y la persistencia GARCH de BTC. Luego un estudio "sintético" con 8 drifts anuales más GARCH(0.972) casi reproduce la trayectoria real y prueba reglas con 0 intentos. TC11 lo impide solo en la Fase 7, no en el protocolo.

Arreglo:
- solo cifras escritas antes del commit que pre-registra el estudio, citadas con commit;
- un número pequeño de parámetros declarado;
- nunca resultados de reglas (Sharpe, DSR) como parámetros;
- nunca series por periodo.

### 11 (Media). Huecos en la definición de ida y vuelta y resize [C]

Evidencia: "An **entry** takes the position from zero to non-zero … A **resize** changes the size without reaching zero". "Why: otherwise a rule that is always in the market could reach the minimum sample of 4.3.b just by changing its size."

Contraejemplos:
- (a) Sin tolerancia: una posición de 1e-9 nunca es cero, así que `min(1, σt/σ)` no genera idas y vueltas. Al revés, si se redondea a cero, aparecen.
- (b) Una regla siempre comprada que sale una barra cada semana suma unas 300 idas y vueltas, con un costo anual de ~10 %, por debajo del 25 % de la compuerta (c). El "Why" no se cumple.
- (c) Dos patas: si una pata llega a cero y la otra no, no está definido.
- (d) Hit rate "per round trip" con resizes dentro: el retorno no está definido.
- (e) La compuerta (c) (Fase 6 D5) usa solo idas y vueltas × 0.40 %, así que la rotación por resizes no se ve.
- (f) `funding_mode="from_position"` vende "a sliver" en cada funding: ¿son resizes "reported apart"? Esto es solo una rareza.

Arreglo: dar una tolerancia de cero (|posición| < ε declarado), que la compuerta de costo use |Δexposición|, y declarar fuera de alcance las dos patas o definirlas.

### 12 (Media). La candidata de volatility targeting está muerta [C]

Evidencia: plan: "an always-long rule has one round trip, so it could not be evaluated (N5)". Lista: "Volatility targeting on buy and hold | M4, synthetic data. Candidate for the next list". Protocolo: "Resizes never count towards the 30".

Por qué importa: en la próxima lista sería "not run — N5 by design" por construcción, salvo que cambie el protocolo, lo que cuesta +1 y una versión nueva.

Arreglo: decirlo en la lista, o quitarla como candidata.

### 13 (Media). Regla 8: qué variante hereda la etiqueta y con qué N [C en el texto]

Evidencia: "Only a frozen rule whose phase label is…". `phase_label` califica la estrategia cosida de la búsqueda. La ficha 33 eligió `donchian_55_20` en 6 de 6 folds de la ventana expansiva, pero `donchian_20_10` en un fold de la ventana móvil.

Ejemplo: una ficha con "indications" eligió variantes distintas por fold. El dueño congela la que más le guste.

Arreglo: la regla congelada se define de forma mecánica en la ficha antes de correr (por ejemplo, la elegida en el último fold expansivo). Decir también si la etiqueta se recalcula con el contador vigente al abrir.

### 14 (Baja). Flujos nuevos que rodean el contador [C en el texto]

Evidencia: "quoted in another dollar currency (USD, USDC, …)"; "A return stream that no existing counter covers … opens its own counter"; "Another exchange, quote currency, instrument or bar size does not open a counter".

Ejemplos: BTC/EUR (no es moneda dólar), un ETF o un futuro fechado de BTC en la Fase 8, o long BTC / short 0.8 ETH (no es la 5.2.e(c), que solo cubre spot+perp) abriría en 1–2. Además, la frase "instrument … does not open" choca literalmente con el contador propio del carry (spot+perp). Y un contador abierto después de v1.3 no recibe los meta-intentos de v1.1–1.3, aunque según el nuevo 5.5 esos cambios "apply to" sus experimentos.

Arreglo: "BTC en cualquier cotización o instrumento con P&L direccional de BTC = el mismo contador; mezclas entre activos → el más alto de los contadores involucrados". Decir también si un contador nuevo hereda los meta-intentos.

### 15 (Baja). El carry queda 1 intento por debajo de su propia regla [C]

La 5.2.f daría 1 + 1 (miradas descriptivas en los notebooks 05, 13, 20 y 21) = 2, y +1 de v1.3 = 3. Como "existing counters are not recomputed", queda en ≥ 2. Con N pequeño, un intento pesa. Arreglo: declararlo, o aplicar la 5.2.f también al carry.

### 16 (Baja). La cláusula "code error after P" [C]

Evidencia: "If a code error is found after P is computed, it is fixed, logged and P is computed again". Si P sale 49 %, se busca un "error" y se vuelve a calcular.

Arreglo: el error se demuestra con un test que falla, commiteado antes del nuevo cálculo; se reportan las dos P y se aplica el presupuesto menor de los dos.

### 17 (Baja). El plan no dice qué es M2 ni M6 [C]

TC1 lista M2 y M6, pero el plan no los define. §1 omite M4. "The reference Sharpe of 1.5 in TC4" está en §4. Arreglo: una tabla corta de paso M → bloque → contenido.

### 18 (Baja). Nombres viejos [C]

- trial-counter:6-7 dice "Dataset = exchange + symbol + instrument + frequency + block".
- trial-counter:32 dice "Binance ETHUSDT spot directional counter".
- protocolo:883 (PC3) dice "Binance ETHUSDT spot directional counter".
- protocolo:494 dice "BTCUSDT delta-neutral carry".

Con el I9 v1.3, el contador es por activo y tipo de exposición. Arreglo: renombrar con una nota, o aclarar que solo es el nombre histórico.

### 19 (Baja). TC7 sin compuerta de datos [C]

La Fase 6 tenía la compuerta (a). TC7 solo tiene (b) y (c). Arreglo: citar la auditoría vigente (notebook 20 para 1d; el M1 de la Fase 6 para 4h) y decir qué pasa si no aplica.

## Preguntas sin hallazgos o con hallazgos menores

- **P2 (más fácil o más difícil).** Más difícil: la regla 8, el +1 a cada contador, el I9 ampliado, resize ≠ ida y vuelta para N5 y los benchmarks reajustados con +1, que es la práctica de las fichas 26 (11), 32 (10) y 35 (10), y B5 también se reajusta. Más fácil: la compuerta (c) no ve los resizes (hallazgo 11), el carry recibe 1 intento menos (hallazgo 15) y la 2.2.d pospone la verificación del precio de marca de "in Phase 6" a "before any live operation" (declarado). No encontré cambios de umbral.
- **P6 (copias de la regla 8).** Revisé las dos copias: solo cambian "in the table below" frente a "in `experiments/holdout-log.md`" y "protocol 1.1.b" frente a "1.1.b". Son equivalentes. Los huecos están en los hallazgos 1 y 13.
- **P5 (+1 según la §5.5).** El +1 a cada contador sigue la nueva lectura y es más estricto. Esa lectura también es un cambio escrito después de ver resultados, pero ya va cubierta por el mismo +1. Es coherente con la AM13.
- **P13 (coherencia entre documentos).** Revisé las ventanas, el contador, TC3/TC4 contra la lista, TC13 contra la regla 8, el README y la nota del catálogo. Los únicos desacuerdos son los de los hallazgos 7, 12, 17 y 18.

## Qué debe arreglarse antes del commit

Hallazgos 1, 2 y 3 (añadir a §4 lo que se fija antes de P), 5 (TC9: mixed contra buy & hold), 6, 7, 8, 9 (por lo menos la familia de la definición, la barra y el benchmark) y 12. Antes del commit de v1.3 conviene también el 11 (tolerancia de cero) y el 13.

## Qué puede esperar

Los hallazgos 4 (puede ir como nota de política en M0b), 10, 14, 15, 16, 17, 18 y 19.

## Qué no pude comprobar

- Los tiempos reales de M1 en la máquina del dueño. Mis cifras salen de `docs/backtester.md`, medido el 2026-12-11 con N = 34 y extrapolado.
- El valor real de P y su sensibilidad a la curtosis, porque no corrí ninguna simulación.
- El umbral de exposición del "mixed", que asume volatilidad constante y un σ derivado (0.61), no medido.
- Si los notebooks tienen otros parientes más allá de lo buscado por texto. Solo los busqué con grep, sin abrirlos ni ejecutarlos.
- El contenido de las enmiendas 1, 3 y 4 más allá de lo citado; las revisé solo con grep.

---

## Notas de Claude Code

**Origen del texto de arriba.** Es la respuesta final del subagente (`general-purpose`, nuevo, sin heredar esta conversación, con el texto exacto del prompt entre INICIO y FIN). El archivo de su transcripción quedó vacío, así que la copié del mensaje de entrega; solo quité la sangría de 2 espacios que el sistema añade a cada línea. No cambié nada más.

**Hora (UTC).** Inicio: 2026-12-21 07:59:40 (Paso 0). Fin: 2026-12-21 08:10:15.

**Paso 0.** Repo limpio, `main` al día, HEAD = `39bafc30e4741dc8a9bc72e3563937b84e803b38`. Los sha256 de `fase7-M0a-aplicar-v13b.py`, `phase-7-plan.md` y `phase-7-sealed-list.md` coinciden.

**Paso 1.** "32 edits applied to 5 files". Los cinco sha256 que imprimió el script (sobre el texto con LF):

| Archivo | sha256 |
|---|---|
| docs/evaluation-protocol.md | 94973aabd277d204b62aabbc598c9b369eda41dd801296a0974924a62c800edd |
| experiments/trial-counter.md | ef311ba5a837302450ad2975a268fb4b2f4d0c4f07c12f3121bb6d4ee560e9d1 |
| experiments/holdout-log.md | ad3382171db0e26467637cb649a0bf531ff9643ca13be21842fa58a105eeba16 |
| docs/model-catalog.md | 60d73a9a42c17e414aca01c669b44a6ca91a666fdc00d4a9cd6d809576fd1f3a |
| README.md | d727f29e72c38825610306ccd3894895c7f2123407a263bb3f2a183f6ac1f9ff |

Las copias de `phase-7-plan.md` y `phase-7-sealed-list.md` en `fase7-M0a-v13\experiments\` conservan sus sha256 (372e1249… y 731bd3dc…).

**git status final del repo.** Limpio: `## main...origin/main`, sin cambios.

**Hallazgos que me parecen falsos o exagerados (comprobación rápida, no exhaustiva):**

- **17, en parte falso.** Dice que el plan no define M2. Sí lo hace: §5, línea 69 ("M2 compares, on synthetic prices, without costs or funding, 'long 1 plus short h' with 'long 1 − h' …"). M4 y M5 se describen en TC12 y TC13. Lo que no encontré definido es M6 (y M7). La frase "'1.5 in TC4' está en realidad en §4" no es un error del plan: la fila TC4 dice "Section 4", así que la referencia es correcta.
- **8, la frase "acotado sin decirlo" es falsa.** El plan sí lo acota, en la línea 18: "The best Sharpe seen for a rule of cards 31–33 and 35 is 1.131". Lo demás del hallazgo sí es válido: la ficha 26 tuvo 1.169344 (`26_f81_regression.md:259`) y no aparece en esa frase.
- **2, número a revisar.** El 711.9 s de `docs/backtester.md:342` es un tiempo DERIVADO para 1,000 repeticiones con N = 34 (b = 0.7166 s por repetición). La extrapolación a ~18–24 min por réplica con N = 69 me parece razonable, pero las 240–320 h dependen de suponer ~800 réplicas externas, cifra que el plan no fija. La conclusión de fondo (hay que fijar el atajo y las repeticiones antes de P) no depende de ese número.
- **6, confirmado.** La línea 495 del protocolo v1.3 dice "Counter before its first experiment = **≥ 1**".

No comprobé el resto de los hallazgos. No arreglé nada.
