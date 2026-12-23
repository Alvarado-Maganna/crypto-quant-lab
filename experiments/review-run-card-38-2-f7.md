## Revisión R4b: solo los cambios del cuaderno y del lanzador de la ficha 38 (rama feat/phase-7-m3-range, HEAD 93d043dbb795beae09cb3c01c70d19a53560c8dc, comparado con 71617b7)

**Veredicto: no hay hallazgos altos ni medios.** Hay 5 hallazgos bajos. Ninguno cambia un número ni impide correr hoy una sola vez. Los 14 hallazgos de R4 quedaron resueltos como dicen RB24–RB33. El bloque de cálculo sigue siendo, sin la sangría, el bloque de la sección 5c de la ficha en el commit de llenado. Ningún resultado se ve antes de que terminen los cálculos y los controles.

Qué hice y qué no:
- No abrí data/. Solo listé los nombres de dos carpetas para confirmar las rutas.
- No usé precios reales. No escribí nada en Descargas: este informe lo tiene que guardar quien me llamó.
- Todas las pruebas corrieron en dos clones temporales dentro del scratchpad, con precios inventados.
- El repo real sigue limpio (`git status --porcelain --untracked-files=all` vacío). Una lectura del lanzador que hice dentro del repo real pudo dejar archivos .pyc en `scripts/__pycache__`, que git ignora.

### Tabla de hallazgos

| # | Gravedad | Lugar | Evidencia | Arreglo propuesto |
|---|---|---|---|---|
| 1 | baja | Celda 3, `DATA_ERRORS["report.build_search_report"]` | La lista no incluye `src/metrics.py:154` ("all returns are equal: skewness and kurtosis are undefined") ni `src/metrics.py:330` ("sigma is 0: the Sharpe ratio is undefined"). Sin embargo, el comentario de la propia celda dice que un SE que no es > 0 "stops first at src/metrics.py:463 or 154". Estos mensajes salen de una cuenta combinada (cosida) sin ningún movimiento en los 2.160 días. Por RB26 serían "label undefined"; hoy irían por el camino de error de código (RB17). SUPUESTO, no medido: en la práctica no se alcanza, porque cada variante tiene 74 y 42 vueltas en la ventana. | Nada antes de la corrida. Si llegara a pasar, anotarlo en la sección 8 como hueco conocido. |
| 2 | baja | Celda 11, `VARIANT_ACTIVITY` (RB32) | `report.metrics_row` calcula el SE de cada variante sin selección (`sharpe_standard_error`) sin `try`. Un `ValueError` ahí ocurriría después del sello y detendría el cuaderno como error técnico. SUPUESTO: no se alcanza (cota de Pearson; las variantes operan). MEDIDO: en el ensayo sale bien (94 / 49 vueltas, 15,7 % / 15,3 % de tiempo dentro del mercado). | Ninguno antes de correr. |
| 3 | baja | `experiments/phase-7-m3-decisions-2.md` RB24 frente a RB17 (sellado) | RB17 termina con "A finished card is never run again", y RB24 permite una segunda corrida después de una ficha terminada. Mi lectura es que RB24 es más específico y coherente con el protocolo 5.1 ("A re-run that only fixes a bug … is not a trial"). Además, solo puede dejar la etiqueta igual o más severa, así que no permite elegir a favor después de ver un resultado. Aun así, la cabecera de decisions-2 dice que, si hay contradicción, gana lo sellado y decide el dueño. | Ninguno antes de correr. Si RB24 se usa algún día, citar en la sección 8 esta lectura (excepción de protocolo 5.1, adoptada antes de la corrida). |
| 4 | baja | `scripts/run_phase7_m3.py`, RB28 d | Solo se fijan las celdas del cuaderno (`CELLS_SHA256`). El lanzador y decisions-2 no tienen un sha fijado, y decisions-2 no está en la tabla de la sección 0 de la ficha. Lo que los protege es `--expected-head` = commit pre-corrida. MEDIDO: `CELLS_SHA256` = `bdbcce701da316ceeade8f605c60f64d2074eb3abd506458ab4be709518da07b`, igual a las celdas en HEAD. | Anotar en el reporte final lo revisado: HEAD `93d043d…`; sha256 de los bytes del lanzador `849240dc4f3c7c14d670157e12fb56674ecefc2acdb3dc9d2ba3192a2b4cb3f5`; sha256 de los bytes del cuaderno `93679cc063208e9d2f87d90e53f0c0528b2fb9652519636c17e6998c8a76fa71`; decisions-2 `ee73cce0…` (verificado). |
| 5 | baja | Celdas 8 y 13 (RB25) | El mensaje "fold k: no eligible variant" no dice si falló el walk-forward principal o el rolling. MEDIDO: el camino se muestra completo y queda en "not evaluable — no eligible variant". RB25 da el mismo resultado en los dos casos, así que es solo información. | Ninguno. Al escribir la sección 7, decir que no se puede saber cuál de los dos falló. |

### Hallazgos de R4: cómo quedaron (con pruebas repetidas)

- **1 (RB28 a–d).** Resuelto.
  - (a) MEDIDO: el control (g) pasa en HEAD, con las 12 líneas del bloque 5c.
  - Mutaciones commiteadas en un clon:
    - semilla 38→39: la detecta (g) y la detecta el hash del lanzador;
    - lambda sin `n=n`: (g) + hash + RB28 c (49 ≠ 94);
    - `n_trials_after=66`: (g) + hash;
    - orden de las variantes invertido: (g) + hash;
    - argumento extra (`initial=1000`): (g) + hash;
    - un `print` de un resultado después de la llamada: (g) lo deja pasar (RB14 permite agregar prints), pero el hash del lanzador lo para;
    - control sin cambios: pasa.
  - (b) MEDIDO: el conteo previo al sello usa el mismo camino que el cuaderno del conteo (mismas barras, columnas, ventana y función) y corre antes del sello.
  - (c) MEDIDO con precios inventados: con "mixed" invertido para en "the verdict's 'mixed' is not the report's"; con un N_final distinto para en "the N of the label differs"; con la lambda para en RB28 c. En los tres casos solo se habían impreso nombres de etapa.
  - (d) MEDIDO: el lanzador para si las celdas en HEAD difieren.
- **2 (RB29).** Resuelto. MEDIDO con un runner falso, 7 escenarios:
  - fallo → copia `attempt1-failed`;
  - relanzar → "no new copy", y luego `attempt2-finished`;
  - relanzar con la ficha terminada → no corre;
  - una copia sin su línea en la bitácora → para;
  - prueba de humo fallida → no hay copia y el número de intento se repite;
  - el cuaderno se volvió a guardar a mano → copia `before-attempt2-…`;
  - 4.º intento → para por RB17;
  - nunca se sobrescribe.
- **3 (RB25), 4 (RB24), 12 (RB33).** Escritos antes de la corrida. Ver los hallazgos 3 y 5.
- **5 y 6 (RB26, RB27).**
  - MEDIDO: la expresión del término de varianza reconoce el mensaje completo ("variance term -1.234e-05 <= 0 …") y da "label undefined"; "fold 3: no eligible variant …" da su propio resultado.
  - Revisé contra src los mensajes de verdict.py:156/292/345/479 y report.py:412: valores de Python `float` (repr "nan"), nombres de criterio con comillas: coinciden.
  - El texto de etapa ya no supone siempre "no eligible variant". Ver el hallazgo 1.
- **7 (RB31).** Resuelto. MEDIDO: un `.py` sin rastrear en notebooks/ para el bloque 1 y el lanzador; un `__pycache__` ignorado no para.
- **8 (RB30).** Resuelto. MEDIDO: pasa con una bitácora CRLF cuya última línea es el inicio. Para si falta la bitácora, si la última línea es un fin o si el HEAD es otro.
- **9.** Mitigado por RB29: borrar una línea de la bitácora cuando ya hay copia hace parar. El resto quedó aceptado en decisions-2.
- **10, 11, 13, 14 (RB32).** Resueltos: la nota en "largest fall inside a day", la frase del 1,93, `simplefilter("always")` sin `append`, y las vueltas y el tiempo dentro del mercado de cada variante, calculados en el bloque 3 y mostrados en el 4.

### Comprobado sin encontrar problemas

- **Ensayo completo** con precios inventados (`n_reps` 20; rutas del sello y de la bitácora en el scratchpad):
  - las celdas 2–22 terminan;
  - los controles de RB28 c sobre los ajustes, folds, N del DSR, benchmarks aleatorios, N de la etiqueta y "mixed" pasan con los tipos reales del reporte;
  - el N se imprime leído (67 / 67 / 67).
  - Bloque 3 en unos 125–147 s con 20 repeticiones (con 1.000 tardará más; no lo medí).
- **Ningún resultado antes de tiempo:** las celdas 8–11 solo imprimen etapas y números ya vistos (74 y 42).
- **Sin paradas nuevas que frenen una corrida correcta:** las rutas de los datos dan los nombres de la ficha, y en Descargas no hay copias, sello ni bitácora de la ficha 38.
- **Nada sellado cambió:** src/, tests/, requirements.txt, docs/, el archivo de decisiones, la ficha y el cuaderno del conteo no cambian entre 71617b7 y HEAD.
- **No hay secretos ni archivos de datos** en el diff.

**Supuesto, no verificado:** el tiempo y el comportamiento con datos reales y 1.000 repeticiones; los costos del motor (sellado, no revisado de nuevo).

**Archivos:**
- Revisados:
  - `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\notebooks\38_range_4h.ipynb`
  - `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\scripts\run_phase7_m3.py`
  - `C:\Users\Ivan Alejandro\Downloads\crypto-quant-lab\experiments\phase-7-m3-decisions-2.md`
- Scripts de prueba:
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\rt\rehearsal.py`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\rt\block1.py`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\rt\mutate.py`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\rt\hashcheck.py`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\rt\launcher_tests.py`
- Salidas:
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_normal.txt`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_noeligible.txt`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_lambda.txt`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_mixedflip.txt`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_nfinal66.txt`
  - `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\156309369281\scratchpad\out_vterm.txt`
