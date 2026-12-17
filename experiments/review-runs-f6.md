# R4: revisión de las corridas M4 de la fase 6 (fichas 31, 32 y 33)

Commit revisado: `e06893f` (rama `feat/phase-6-m4-runs`).

**Cómo lo revisé.** Hice un clon temporal fuera del repo y ejecuté las celdas de los tres notebooks con datos inventados de 1h, 1d y funding. Solo cambié `n_reps`: 2 y 6 en el 31; 2 y 10 en el 32 y el 33. También preparé a mano situaciones para el bloque 4 y probé el lanzador con un runner falso en 9 situaciones. No abrí `data/` y no ejecuté el lanzador sobre los notebooks reales. Al terminar, el repo seguía limpio en `e06893f` y borré la carpeta temporal.

## Hallazgos

| # | Gravedad | Dónde | Qué pasa | Cómo lo comprobé | Corrección mínima |
|---|---|---|---|---|---|
| 1 | **Alto** | `scripts/run_phase6_m4.py`, `check_before` (~176-197), junto con T7 y T9 | Si un error del 32 o del 33 se arregla en un commit nuevo (T7), el lanzador obliga a repetir **todas** las fichas anteriores. Con `--start-at 33` se detiene porque 31 y 32 no terminaron en el commit nuevo. Tampoco arranca mientras 31 y 32 tengan salidas sin commit. La única salida es `git checkout` de esas salidas, y no se guarda copia: se pierden los números que T6/T7 piden comparar. Cada repetición gasta intentos: con dos arreglos en el 33, la ficha 31 llega al tope de 3 intentos sin haber fallado nunca. | **Probado** con runner falso: "has uncommitted changes and this launcher did not run it at <nuevo HEAD>" y luego "31_… already has 3 attempts". | Escribir antes de correr una decisión nueva (T13) y programarla: aceptar `--start-at N` si las fichas anteriores terminaron en un commit cuyo `git diff --name-only` contra HEAD solo toca notebooks posteriores, aceptando sus salidas sin commit. Copiar siempre antes de limpiar. Contar el intento solo a la ficha que se vuelve a correr. |
| 2 | Medio | Lanzador, `launch` | Si se lanza sin `--start-at` después de un corte en el 32, o otra vez cuando ya terminaron las tres, vuelve a correr en silencio las fichas terminadas. Gasta intentos y hace una segunda corrida de la ficha. | **Probado**: rc=0, "attempt 2" en las tres. | Que por defecto empiece en la primera ficha que no terminó en HEAD, o que pida un argumento explícito para repetir. |
| 3 | Medio | Lanzador, `attempts_so_far` | Un fallo del smoke test cuenta como intento aunque no corra ninguna celda ni se lea ningún dato. Tres fallos así bloquean la ficha. Choca con T4: una ficha corre desde que empieza el cálculo principal. | **Probado**. | No contar `SmokeTestFailed`, o escribir el `start` solo después del smoke test. |
| 4 | Medio | Los 3 notebooks: celda 3 (`display.max_colwidth = 90`), que afecta a las celdas 13 y 17 | Los textos largos se cortan con "…". En "sensitivities" no se ven todas las sensibilidades, y de ellas depende la firmeza. En la línea del interruptor no se ve el saldo final con y sin interruptor. | **Probado** en texto ("bootstrap seed 133: Fal...", "(kil..."). Que el HTML de Jupyter corte igual solo lo leí. | `pd.set_option("display.max_colwidth", None)`, o imprimir esas cadenas fuera de la tabla. |
| 5 | Medio | Celda 16 (`rep.to_markdown()`) y encabezado ("block 4 shows only what card section 5 asks") | El informe completo muestra más de lo que pide la §5. Incluye un DSR y un percentil "max of N, sensitivity" con N = 42/52, mientras la etiqueta usa N = 54. Aparecen dos DSR distintos sin explicación. | Leído y visto en las salidas: "DSR ≤ 0.007, N = 42" frente a "DSR ≤ 0.006, N = 54". | Una línea antes de la celda 16 que lo explique, y corregir la frase del encabezado. |
| 6 | Bajo | Celda 15 | En "label pending" no se imprimen `label_inputs` aunque ya se hayan calculado. El dueño se queda sin el DSR y el percentil con N = 54 que necesita para decidir (T11). | **Probado**. | Imprimirlos si existen. |
| 7 | Bajo | T2 frente al plan D13; notebook 33 `N_AFTER = 54` | D13 cuenta las fichas que *corren*. T2 fija 54 "aunque una ficha posterior no termine". Si el 31 o el 32 nunca llegan al cálculo principal, D13 daría menos de 54. Usar 54 es más conservador, pero manda D13. | Leído. | Dejar escrito que en ese caso decide el dueño. |
| 8 | Bajo | Lanzador | (a) Un `.ipynb` dañado por un corte de luz mientras se escribe lanza una excepción sin capturar. (b) Si la bitácora se borra o se daña, los intentos vuelven a 0 y las líneas mal formadas se ignoran sin aviso. | (a) Leído. (b) Probado en parte. | Convertir (a) en `LaunchStopped` y avisar de las líneas que no se entienden. |
| 9 | Bajo | Lanzador, energía | La batería solo se revisa al arrancar. `SetThreadExecutionState` no impide la suspensión al cerrar la tapa ni la hibernación por batería crítica. | Leído. | Pedir al dueño tapa abierta y cargador conectado. |
| 10 | Bajo (sospecha) | Bloques 3 y 4 | Nada se guarda en disco hasta el final. Una excepción en `criteria_from_report` o `verdict`, o en una celda del bloque 4, obliga a repetir 2-3 h con un intento más. No lo pude provocar con datos plausibles. | Sospecha. | Ninguna obligatoria. |

## Respuestas a las 9 preguntas

1. **¿Calcula lo que pide la §5, §5b y §5c?** Sí. La §5c está copiada literal en los tres. Están los criterios (i)-(iii), más el (iv) en el 32, el veredicto, "mixed", la etiqueta con N_final = 54 y todos los informativos. En el 33, los gemelos salen como "not computed" (AM5). No falta nada. Sobra el informe Markdown completo y la línea de SR₀ con V(a)/V(b) (hallazgo 5). Nada se calcula de otra manera.
2. **¿Los números son lo que dice su nombre?** Sí, lo seguí hasta el código:
   - (i) Sharpe con costos × 1, en filas diarias.
   - (ii) `dsr_min` con N = 42 / 52 / 54.
   - (iii) Max of N con N = 2 / 5 / 2 variantes, semilla 31 / 32 / 33, costos × 1.
   - (iv) Máximo de `sharpe_x1` de B1-B5.
   - Etiqueta: DSR y percentil recalculados con N = 54, semilla `seeds[0]` y 1.000 repeticiones (T3). En el 33 se reutilizan los del informe, que ya tiene N = 54.
   - `sharpe_costs_x2` sale de `rep.x2`. La referencia SR₀ impresa da 0.996, 0.942 y 0.948, igual que las fichas.
3. **¿Los datos de entrada son los correctos?** Sí. El sha256 se comprueba antes de abrir cada archivo, también el de 1d. Los límites son: 1h ≤ 2025-11-30 23:00, 4h ≤ 20:00, 1d ≤ `DEV_END`, funding < 2025-12-01, `assert_no_holdout(require_dev=True)` y solo velas completas. No veo forma de que entren datos posteriores al 2025-11-30.
4. **Casos de la parte que muestra resultados.** Probé con y sin interruptor, con N5 cumplido y sin cumplir, las etiquetas pass, indications, nothing y not evaluable, "label pending" (por NaN y por "ex best year n/a") y años negativos. Nada falló en situaciones reales. Lo confuso está en los hallazgos 4, 5 y 6. Los periodos sin operaciones no los pude forzar de forma realista.
5. **¿Aparece algún resultado antes de terminar los cálculos?** No: ni en la pantalla, ni en la bitácora (solo inicio, fin, estado y tipo de error), ni en el `.ipynb`, que se escribe al final. El 31 terminado sí queda con sus resultados en disco mientras corren el 32 y el 33, como aceptan T1 y T9.
6. **Tiempo y memoria.**
   - Por cada repetición: unos 7,75 s en el 31, 6,9 + 2,1 s en el 32 y 7 s en el 33.
   - Parte fija: unos 280 s en el 31 y unos 20 s en los otros.
   - **Con 1.000 repeticiones: unas 2,7 h + 2,5 h + 2,0 h, en total unas 7 h.** Lo medí con tres procesos en paralelo, así que puede ser algo menos, pero es más que las 5-6 h anunciadas.
   - La celda más larga dura unas 2,2 h, bajo el límite de 12 h.
   - Memoria: 110-150 MiB por kernel, estable con 2 o con 10 repeticiones. Cabe en 1 GB libre.
7. **El lanzador en cada situación.**
   - Todo bien: corre 31 → 32 → 33.
   - Batería: se detiene.
   - Corte de luz en una ficha: se relanza en el mismo commit; cuenta como un intento más.
   - Relanzar sin `--start-at`: repite fichas ya terminadas (hallazgo 2).
   - Error en el 31 arreglado en un commit nuevo: funciona.
   - Error en el 32 o el 33 arreglado en un commit nuevo: hallazgo 1.
   - Bitácora o notebook dañados: hallazgo 8.
   - El lanzador nunca lee resultados.
8. **¿T1-T12 contradicen algo o dejan huecos?** Tres puntos:
   - T2 choca con D13 (hallazgo 7).
   - T7 y T9 juntos no dicen qué hacer con las fichas ya terminadas cuando se arregla una posterior. Habría que decidirlo después de haber visto resultados (hallazgo 1).
   - T4 choca con que el smoke test cuente como intento (hallazgo 3).
   - Lo demás es coherente con la enmienda, el plan y las fichas.
9. **¿Algo más que pueda invalidar las corridas?** No encontré look-ahead, costos que falten ni un N equivocado. Fuera de alcance: en el preflight, "Active bars" sale igual en las dos variantes. Según `preflight_counts`, son las velas de la ventana y no las velas con posición: el nombre confunde, pero no es un error.

## Qué no pude revisar

- Los archivos reales: el formato de la vela 1d, que el preflight no cargó, y el índice del funding.
- Las corridas con 1.000 repeticiones.
- El renderizado HTML de Jupyter y la suspensión real de Windows.
- Si dos corridas iguales dan exactamente los mismos números, que es la base de T6.

**Veredicto: se puede correr después de corregir el hallazgo 1** (decidir y programar qué pasa con las fichas ya terminadas cuando se arregla una posterior, sin perder sus salidas ni sus intentos). Conviene corregir también el 2, el 3 y el 4, que son cambios pequeños.

Guardé el informe en: C:\Users\Ivan Alejandro\Downloads\fase6-M4-R4-revision.md
