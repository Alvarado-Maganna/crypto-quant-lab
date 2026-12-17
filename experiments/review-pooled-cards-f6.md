# Revisión R5 — fichas 34, 35 y 36, notebook de conteo y `src/pooled.py`

HEAD revisado: `1dcc416d3c2f2f48c0110c29c654e5e95479b09f`. No modifiqué nada en el repo, no abrí `data/` y no corrí el notebook de conteo. Mis pruebas usaron un clon fuera del repo con datos inventados.

## Resumen (5 líneas)

1. **Todavía no se debe sellar.** El código de conteo está bien; los problemas están en el candado del sello y en reglas que faltan.
2. **Alto (1):** el notebook calcula "el sello" como el último commit que tocó las fichas. Si alguien cambia `src/` y vuelve a tocar las tres fichas, el candado lo acepta. En mi copia bajé el mínimo de 30 a 10 y dos fichas pasaron de "no corre" a "corre".
3. **Medio (5):** el candado no mira las reglas ni el propio notebook; falta decir qué sigue si el notebook se detiene; el M6 no hereda varias reglas de corrida; hay corridas que pueden acabar sin etiqueta; y no se dice qué N manda en una etiqueta ya calculada.
4. **Bajo (6):** texto y consistencia.
5. Corregir esto no exige cambiar variantes, ventanas, umbrales ni modelos. **Veredicto: pedir cambios antes del sello.**

## Tabla de hallazgos

"NB" = `notebooks/34_36_phase6_preflight.ipynb` (línea del archivo JSON; celda 2).

| # | Sev. | Archivo y línea | Qué pasa | Evidencia | Consecuencia | Corrección mínima |
|---|---|---|---|---|---|---|
| 1 | **Alto** | NB 125–128; promesa en NB 18 y 133 | El "sello" es el **último** commit de las fichas, no el commit donde se sellaron. Por eso se mueve solo. Además, comparar las fichas contra ese commit nunca puede fallar. | Copia con datos inventados. (a) Cambié `MIN_ROUND_TRIPS` de 30 a 10 en `src/phase6_preflight.py` y lo guardé: se detiene, correcto. (b) Mismo cambio, más una línea agregada a las tres fichas en otro commit: imprime "seal check passed… are those of the seal". Las fichas 34 y 36 pasaron de "not run — N5 by design" a "run", y el N_final de 64 a 68. | Permite correr con código o fichas distintos del sello y cambiar una compuerta. Solo lo notaría quien compare a mano el hash impreso. | Definir el sello como el commit donde la línea Status pasó a "sealed", buscado en la historia o escrito como constante en el commit previo a la corrida. Comparar contra ese commit `src/`, `tests/`, `requirements.txt` y las secciones 0–5 de las fichas. |
| 2 | Medio | NB 119 y 128; fichas 34:28–42, 35:27–41, 36:27–41 | El candado no revisa los 8 documentos de reglas, aunque las fichas anotan sus hashes y dicen "they win". Tampoco revisa el propio notebook. | Cambié y guardé `pooling-decisions-f6.md` y `phase-6-amendment-2.md` después del sello: corrió completo. Con el notebook modificado sin guardar, también dice "seal check passed". | Una regla que manda sobre la ficha puede cambiar después del sello sin que nada avise. | Comparar los 8 hashes de la ficha con los de HEAD. Exigir que el notebook en disco sea igual al de HEAD. |
| 3 | Medio | 34:247–249, 35:254–255, 36:233–235; AM6; U19; NB 126 | No está claro qué hacer si el notebook se detiene después del sello. AM6 dice: arreglar, anotar en la sección 8, +0. | Anoté algo en la sección 8 de **una** ficha y el notebook quedó bloqueado: "they must be sealed together". Si se anota en las tres, el sello se mueve (hallazgo 1). Si el arreglo toca `src/`, AM6 dice +0, pero U19 dice "stop, the owner decides", y solo habla de corridas. Tampoco hay regla si falla la respuesta conocida (BTC ≠ 28/13 o 30/16) o si falla después de imprimir conteos. | Obliga a improvisar, quizá ya con conteos vistos. | Agregar una regla breve: qué se arregla con +0, quién decide si toca `src/`, cómo se vuelve a sellar y qué pasa si ya se vio algún conteo. |
| 4 | Medio | `pooling-decisions-f6.md:35` (U19); 34:360, 35:384, 36:345 | El plan B hereda T4, T6, T7 y T13–T15. **No** hereda T1 (los tres notebooks guardados antes de correr el primero), T3 (repeticiones y semilla de la etiqueta), T5 (resultados solo al final), T9 (una falla técnica detiene la cadena), T10 (revisar hashes) ni T11 (etiqueta que no se puede calcular). | Busqué T1, T5 y T9–T12 en las tres fichas y en U1–U21: no aparecen. D-12 y "Code pin" cubren solo parte de T9 y T10. T3 queda fijado solo por los valores por defecto del código. | Hoy ninguna regla impide escribir o ajustar el notebook 35 o 36 después de ver el resultado de la 34. | Agregar T1, T3, T5 y T9–T11 a U19, o exigir un archivo de decisiones del M6 antes de la primera corrida. |
| 5 | Medio | `src/search.py:257`; `verdict.phase_label`; 34:306–310, 35:317–322, 36:291–295 | Hay corridas que pueden acabar **sin etiqueta**, y la "closed list" no las incluye: (a) ninguna variante elegible en un tramo (todas con σ = 0); (b) la etiqueta da `ValueError`; (c) se agotan los 3 intentos. | (a) Reproducido: "fold 3: no eligible variant (every in-sample Sharpe is undefined)". U1 dice que σ = 0 no es elegible, pero no qué pasa si ninguna lo es. (b) y (c): leído en el código; `run_status="run"` sin veredicto da error. | La ficha ya sumó sus intentos, pero no se sabe su etiqueta ni si cuenta como cerrada. Decidirlo después de ver datos rompe el pre-registro. El caso (a) importa más en la 34, cuyo primer entrenamiento dura 213 días. | Fijar ahora un resultado para cada caso y agregarlo a la lista cerrada. |
| 6 | Medio | T15; 34:300, 35:311, 36:285 | N_final depende de qué fichas corren **después**. Si la 34 calcula su etiqueta con 68 y luego se abandona la 36 antes de empezar, el N_final correcto sería 66. | T2 decía "this value is never lowered", pero U19 no lo hereda. T15 remite a D13, que cuenta solo las que corren. Nada dice si la etiqueta ya impresa se recalcula. | Dos N posibles para una etiqueta ya vista. | Escribir si la etiqueta final se calcula al terminar las tres o si se conserva el N previsto tras el conteo. |
| 7 | Bajo | Ficha 35:232 contra 26:137, 26:159 y 32:188 | La 35 quita cosas de la 26 sin declararlo: la prueba de fuga con precios cambiados, el aviso de que un tramo nuevo puede cambiar la posición a mitad de semana, la tasa de equilibrio (0.195) y el tope (154), y la aclaración de cómo leer "net of costs × 2". | Búsqueda de texto. La prueba de fuga sí existe en `tests/test_pooled.py:647`. | No cambia criterios ni contador. | Agregar una línea por cada punto. |
| 8 | Bajo | 34:87–94, 35:87–94, 36:85–92 (D-3) | La tabla solo dice que el notebook 15 vio ETH en el bloque visto. También lo hicieron el 01 (hasta 2026-11-13), el 05 (hasta 2026-11-16), el 09 (hasta 2026-11-23) y los 06–08 (capturas o velas de 2026-11). | Salidas guardadas de esos notebooks. | La declaración queda incompleta. | Agregar la fecha final de cada notebook. |
| 9 | Bajo | 34:113, 35:113, 36:111 (D-7) | Dice que con pocos bloques el percentil "says little". Con **un solo** bloque, el criterio (iii) falla siempre. | Prueba con al menos una moneda siempre comprada: 1 bloque, todo el azar igual a la estrategia, percentil reprobado con margen 0.0 → "refuted". | Se podría leer como evidencia en contra lo que es falta de variación. El cálculo sigue a U2. | Decirlo así en D-7. |
| 10 | Bajo | `trial-counter.md:28` | El contador de ETH no tiene columna; solo existe en una nota. Las fichas 34–36 deben sumar a los dos contadores. | Encabezado de la tabla. | Riesgo de olvidar la suma en ETH. No cambia ningún N, que usa BTC. | Fijar dónde se anota. |
| 11 | Bajo | 34:150, 35:144, 36:143 | Dicen que las compuertas pasaron "on 2026-12-16". El notebook 28 imprime 2026-12-17 01:00:31–01:00:38 UTC. | Salida guardada del notebook 28. | Mezcla hora local con UTC. | Poner la fecha UTC o decir "local time". |
| 12 | Bajo | NB 124 | El filtro acepta cualquier "sealed 20AA-MM-DD". El notebook también corre dos veces sin avisar. | Status "draft, to be sealed 2026-12-18": corrió. Dos corridas seguidas: ambas completas. | Los números son los mismos, pero 4.3.b pide una sola estimación. | Exigir "sealed" y rechazar "draft" o "to be". Decir en una línea qué pasa si se repite. |

## A. Reglas → fichas

Revisé 71 reglas: AM1–AM13, U1–U21, S1–S17, T1–T16 y PC1–PC4. Los 8 hashes de reglas de las fichas coinciden con HEAD. Solo estas faltan, difieren o son ambiguas:

| Regla | Estado |
|---|---|
| AM6 / S14 | Está en las tres, pero choca con el candado (hallazgo 3) |
| AM12 | Dice "about 6 months"; la ficha 34 lo precisa en 213 días y lo declara |
| T1, T3, T5, T9, T10, T11 | No heredadas o cubiertas solo en parte (hallazgo 4) |
| T2 / T15 | Ambiguas para una etiqueta ya calculada (hallazgo 6) |
| U1 | No dice qué pasa si ninguna variante es elegible (hallazgo 5) |
| U2 | Está; falta el caso de un solo bloque (hallazgo 9) |

## B. Fichas 25–27 → 34–36

| Diferencia | Regla que la autoriza | ¿Declarada? | Qué cambia |
|---|---|---|---|
| Dos cuentas de 500 en vez de una de 1,000 | PC1, U16 | Sí | Los resultados |
| La variante se elige con la cuenta sumada | U1 | Sí | Los resultados |
| El azar mueve las dos monedas juntas | U2 | Sí | Criterio (iii) |
| Idas y vueltas efectivas | PC2, U17 | Sí | Compuerta (b) y muestra mínima |
| Tope de costo por moneda | D5, U8 | Sí | Compuerta (c) |
| 34 entrena desde 2020-06-01 | AM12 | Sí | Los resultados |
| N y semillas nuevos | PC3, U9, U13 | Sí | Criterios (ii) y (iii) |
| 35 suma 10; la 26 sumó 11 | U9; el +1 de la 26 era por un cambio propio | Sí | Contador |
| B1–B5 como cuentas sumadas | U9, U10 | Sí | Criterio (iv) |
| 36 ya no calcula TSMOM(20) | Cita U10, pero U10 tampoco menciona la coincidencia con SMA(20), que sí se conserva. La razón es débil; que la 33 también la quitó está en AM5 | Sí | Solo informativo |
| 35 pierde los avisos del hallazgo 7 | Ninguna | **No** | Solo informativo |
| Nuevo: resultados por moneda, bloques, azar por separado | U2, U11 | Sí | Solo informativo |

Las variantes, sus parámetros, los umbrales (0.742 / 0.676 / 0.95 / 95), las ventanas de prueba y la purga son los mismos.

## C. Código contra reglas

Escribí mi versión antes de abrir `src/pooled.py`. Sí había leído antes las funciones de una moneda que reutiliza (conteo, compuertas y `shuffle_spells`), así que en esas piezas la independencia es parcial.

Fueron **61,056 comparaciones y 1 diferencia**:

| Pieza | Comparaciones | Difieren |
|---|---|---|
| Intervalos de cada moneda | 6,000 | 1 |
| Idas y vueltas efectivas | 3,000 | 0 |
| Compuertas de una variante / ruta / rejilla de compuertas | 3,000 / 3,016 / 32,040 | 0 |
| Estimación de F8.1 | 3,000 | 0 |
| Azar: mismos sorteos / misma unión / lo que debe conservarse | 3,000 / 3,000 / 3,000 | 0 |
| Suma: saldo / retornos | 500 / 500 | 0 |
| Corrida contra conteo: intervalos / efectivas | 500 / 500 | 0 |

- **Los casos incluyen** operaciones que se tocan, abiertas al inicio y al final, moneda que nunca opera, moneda siempre comprada y velas faltantes.
- **La diferencia:** casi con seguridad es el caso de vela faltante justo en el día final. Reproduje ese caso aparte: el repo cierra en `end` y mi versión en la vela siguiente. No cambió ningún conteo, y las dos monedas sí tienen la vela del 2025-11-30.
- **F8.1 con el calendario real:** 308 decisiones, 38.5 por moneda, 38 para (b) y 2.602315 % para (c). Coincide con U7 y U8.

## D. Información del futuro

- Cambié los datos desde una fecha, con un factor distinto por vela y por columna, en una moneda a la vez: 52 fechas × 2 monedas, con las variantes de las tres fichas y B1–B5.
- **378,128 decisiones anteriores al corte comparadas; 0 cambiaron.** Después del corte cambiaron 52,561, así que la prueba sí detecta cambios.
- **3,360 ajustes de F8.1 comparados:** 0 cambiaron por datos de la otra moneda y 0 por datos dentro de la purga o posteriores.
- Los datos de una moneda sí influyen en la otra por un solo camino: la **variante común** de cada tramo (11,523 decisiones posteriores al corte). Eso es lo que dice U1 y la ficha 35 lo declara.

**Sin hallazgos.**

## E. Notebook de conteo

| Pregunta | Respuesta |
|---|---|
| ¿Sin sello, con cambios sin guardar en las carpetas que vigila, o con otro archivo de datos? | Se detiene en los tres casos, antes de leer tablas |
| ¿Con código o fichas distintos del sello? | **Sí se puede** (hallazgo 1) |
| ¿Con reglas o notebook cambiados? | **Sí se puede** (hallazgo 2) |
| ¿Dos veces? | Sí, sin aviso (hallazgo 12) |
| ¿Muestra algo más que conteos? | No: ni precios, retornos, tasas ni fechas de operaciones |
| ¿Cada número sale de la función correcta? | Sí. Programé aparte las cuatro señales en dos monedas: 0 diferencias. Los 4 renglones contados coinciden en idas y vueltas, efectivas y costos |
| ¿Si se detiene a la mitad? | Si falla la respuesta conocida, no imprime conteos ni lee ETH. Lo que falta es la regla de qué sigue (hallazgo 3) |

## F. Contador y N

| Ficha que corre | N |
|---|---|
| 34 | 56 |
| 35 | 64, o 66 si corrió la 34 |
| 36 | 56 / 58 / 66 / 68 |
| N_final con las tres | 68 |

- Parte de ≥ 54 en BTC: 33 + 7 + 2 + 10 + 2. Coincide con las fichas, U12 y el contador.
- ETH: 1 por la versión 1.2 del protocolo, +1 por AM13 = ≥ 2. Nunca decide el N.
- No encontré intentos sin contar. Las variantes de BTC en 1d vuelven a sumar, incluidas las de F8.1 ya contadas en la 26. Está declarado (D11) y hace la prueba más difícil, no más fácil.
- Único detalle: dónde se anota ETH (hallazgo 10).

## G. Declaraciones

| Afirmación | Resultado |
|---|---|
| "Ninguna regla de compra o venta se probó en ETH" | No encontré ninguna en los notebooks |
| Lista de notebooks con ETH | Completa; falta precisar fechas (hallazgo 8) |
| Notebook 20 "solo metadatos"; notebook 28 sin precios ni tasas | Cierto |
| Resultados de BTC en 1d vistos solo en la 26, para estos tres modelos | No encontré nada que lo contradiga |
| Correlación 0.79 | 0.793 en el notebook 16 |
| 38 contra 22 y 230 contra 53; 87 % del tiempo comprado | Cierto (fichas 26 y 32) |
| 6,587 cobros; primera señal 2020-03-09 y 2020-05-26 | Cierto, aritmética rehecha |
| 213, 274 y 193 días de entrenamiento | Cierto |
| SR₀ 1.046 / 0.953 / 0.959 / 0.974 / 0.979 / 0.983 | Cierto, recalculado |
| 1,794 y 2,160 días; 0.742 y 0.676 | Cierto |
| `src/` y `tests/` iguales a `7057bc8` | Cierto |
| Compuertas pasadas "on 2026-12-16" | Es la fecha local, no UTC (hallazgo 11) |

## H. Después del conteo

| Caso | ¿Hay regla escrita? |
|---|---|
| Cualquier combinación de fichas que pasan o fallan | Sí |
| Falla una variante y la otra no | Sí: falla la ficha |
| Fallan (b) y (c) a la vez | Sí: "cost gate", fuera del plan B |
| El notebook se detiene por error | **Incompleta** (hallazgo 3) |
| Corrida con menos de 30 efectivas | Sí: "inconclusive" → "not evaluable", y los intentos cuentan |
| Corte de luz o kernel muerto | Sí: T6 |
| Tres intentos agotados, ninguna variante elegible o etiqueta imposible | **No** (hallazgo 5) |
| Ficha abandonada antes de empezar | Parcial (hallazgo 6) |
| Dos fichas con buena etiqueta | Sí: U20 |
| Ninguna con buena etiqueta | Sí: plan C |

## I. Lo que más me preocupa

- **El mensaje "seal check passed".** Dice más de lo que comprueba. Quien lea la salida creerá que fichas y código son los del sello, y eso solo es cierto si nadie volvió a tocar las fichas.
- **Sospecha, no comprobada:** la ficha 34 elige la variante de 2021 con 213 días. Si en ese periodo ninguna moneda opera, la corrida termina en error (hallazgo 5a). No lo miré con datos reales, como se pidió.

## Qué comprobé y estaba bien

- Suite completa en el clon: **1,130 pruebas pasan**.
- Los fragmentos de código del M6 de las tres fichas corren de principio a fin con datos inventados y 20 repeticiones: 1,794, 2,160 y 2,160 días, y la muestra mínima usa las idas y vueltas efectivas.
- Los cambios del PR #43 en `report.py`, `search.py`, `kill_switch.py`, `f81_ridge.py` y `verdict.py` son reorganización. No vi cambios de resultado para una moneda; las pruebas existentes pasan.
- No hay claves ni archivos de datos en el diff. El notebook no tiene salidas guardadas.
- El repo quedó limpio y en el mismo commit.

## Qué no pude comprobar

- Que los archivos reales de `data/` tengan los sha256 escritos (no los abrí).
- Los conteos, señales o resultados reales.
- El notebook dentro de Jupyter: ejecuté sus celdas como script, con los sha256 y las cuentas conocidas cambiados por los inventados.
- Las corridas con 1,000 repeticiones y su duración.
- Lo que se haya mirado fuera del repo. No encontré sesiones guardadas dentro de él.

Scripts de prueba (temporales): `C:\Users\Ivan Alejandro\AppData\Local\Temp\claude\s\570376246992\scratchpad\r5\` — `mine.py`, `cmp.py`, `leak.py`, `sig.py`, `mk.py`, `m6.py`.

**Conteo: 1 alto, 5 medios, 6 bajos. Veredicto: pedir cambios antes del sello.**