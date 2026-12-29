# Comprobación corta del segundo commit del estudio de "lo que cayó" (d0829f46ad1f6767e3c140a6b8ccb27d013cbd3d, contra d437851a67463e1ecc9bd46fccf23154afb980b3)

Solo datos inventados. No edité nada del repositorio ni hice la corrida completa. Las pruebas se hicieron en copias temporales, con semilla 1 o semillas mías.

**Veredicto: pedir un cambio de texto antes de correr. 0 STOP, 0 altos, 1 medio, 2 bajos.**

- **El medio (C1):** F6, punto 6, choca con PF9 y OD3 del protocolo. No cambia ningún número de la corrida ni los puntos 1 a 5 de F6. Sí cambia **una regla escrita**: el veredicto y la etiqueta que recibiría la tarjeta.
- **Por qué arreglarlo antes:** después de la corrida, sería cambiar una regla tras ver el resultado.
- **El código y los 13 errores plantados:** bien. Las pruebas atrapan ahora los 13.

## Hallazgos nuevos

### Medio

**C1. F6, punto 6, da un veredicto distinto al del protocolo y dice que el protocolo no cambia.** `experiments/phase-9-fallen-design.md:50`, contra `docs/evaluation-protocol.md`, PF9 (sección 13) y OD3 (sección 14).

| Caso | Protocolo | F6, punto 6 |
|---|---|---|
| Ningún percentil de "indications" sirve y la tarjeta **no cumple** PF9 | "refuted", etiqueta "nothing" | "inconclusive", "not evaluable" |
| Ningún percentil sirve y la tarjeta **sí cumple** PF9 | "confirmed", "indications" o "pass" | "inconclusive", "not evaluable" |
| La tarjeta cumple PF9 con 90, pero no el percentil nuevo | "confirmed", "indications" o "pass" | "refuted", sin etiqueta |

- PF9 reserva "inconclusive" para cuando no se cumple PF8. OD3 dice que la etiqueta de PF9 "is given as always and does not change".
- **La primera fila es más blanda que el protocolo:** una regla que falla claramente saldría "inconclusive" en vez de "refuted". Eso contradice "Nothing here makes a door easier".
- Las otras dos filas solo endurecen. Aun así cambian una etiqueta que el protocolo define, y la enmienda 4 dice que el protocolo gana sobre ella. Alguien podría sostener que la condición añadida no vale. Las dos veces anteriores que se añadió una condición a una etiqueta (8.4.c y la línea de equipos de PF9) se hizo con una versión nueva del protocolo.
- El código actual sigue al protocolo: `src/basket_grade.py:165-170`.
- **Con la puerta abierta el choque es menor.** OD2 llama "fit for practice" a quien cumple su lista, y aquí se añade una condición. Solo endurece y no toca OD5 ni OD6.
- **Arreglo, opción 1 (sin tocar el protocolo; la que recomiendo).** La tarjeta da el veredicto y las etiquetas del protocolo sin cambios. Al lado va una línea aparte: "extra condition of the sealed list: met / not met / no percentile was enough". Si no dice "met", esa etiqueta **no se puede usar**: no abre el holdout, no apoya ninguna afirmación y, en la puerta abierta, no permite papel. Texto posible para el punto 6:
  > "The card gives the verdict and the labels of the protocol, unchanged. Next to them it says whether the extra percentile of the sealed list was met. If it was not, or if no step was enough (point 3), that label cannot be used: it does not open the holdout, it supports no claim, and 'fit for practice' does not allow paper."

  El punto 3 tendría que decir lo mismo: "cannot use that label" en vez de "cannot receive".
- **Arreglo, opción 2.** Dejar el punto 6 como está y sacar una versión nueva del protocolo antes de sellar la lista. En ese caso, quien falla PF9 debe seguir saliendo "refuted".
- Es una decisión del dueño.

### Bajos

**C2. Las pruebas no atrapan contar como cambio un simple ajuste de peso en 2-7.** `src/fallen_bar.py:132`; `tests/test_fallen_bar.py`.
- El código está bien: solo cuenta cuando un mercado entra o sale, como pide PF8.
- Planté el error (comparar los pesos en vez de si hay posición) y las 25 pruebas pasaron. Ese error cambiaría qué mundos cuentan. En "vols" con media 1.2 y ruido fat, solo el 55 % llega a 30 cambios (medido con 1,000 mundos).
- **Arreglo:** una prueba con pesos que cambian de tamaño sin entradas ni salidas, que debe dar 1 solo cambio.

**C3. Las tablas informativas nuevas tienen poca prueba.** `src/fallen_bar.py:181,208-223`. El código está bien y nada de esto decide. Sobreviven cuatro errores míos:
- calcular la mediana solo con el primer bloque;
- que `by_memory` no pida los 1,000 mundos;
- que `by_memory` incluya a los "buenos";
- que `too_few` incluya a los "buenos".
- **Arreglo:** ampliar `test_what_the_tables_warn_about` con un caso "bueno" de pocos mundos y otro sin habilidad con pocos mundos y muchos pases, y probar la mediana con dos bloques.

C2 y C3 pueden quedar anotados: no impiden correr.

## Los hallazgos anteriores

| Hallazgo | Estado | Comentario |
|---|---|---|
| A1 | Resuelto | F3 cita las 29 operaciones de la hoja, los 31 meses estimados y la mediana de 11, y dice que es una elección prudente. Se guardan la mediana y el resultado por memoria. El dueño aceptó. |
| A2 | Resuelto | La media de 1.2 está en las dos ideas, en F2, en el código y en las pruebas. |
| M1 | Resuelto | F8 dice cuándo y por qué se fijaron los 20,000 mundos, y que 2-7 está en el borde. |
| M2 | **A medias** | Ya dice qué haría volver a la idea, qué documento fija el percentil y que el código lo recibirá con pruebas. El veredicto y la etiqueta chocan con el protocolo (C1). |
| M3 | Resuelto | Se atrapan los 13. Quedan los huecos menores C2 y C3. |
| M4 | Resuelto | Está dicho en F5 y junto a la tabla. |
| M5 | Resuelto | `cases.json` se escribe antes de decidir, y hay una prueba. Un corte a mitad del cálculo sí perdería todo, porque los casos se guardan al terminar los 108. |
| B1 | Resuelto | SciPy queda en `run.json`. No está en `requirements.txt`, a propósito. |
| B2 | Resuelto | F3 dice que volver a pesos iguales cada mes es lectura propia. |
| B3 | Resuelto | F2 explica los 16 mercados y cita la nota, que lo confirma. |
| B4 | Resuelto | Los casos que no deciden se nombran junto a la decisión y en `decision.json`. |
| B5 | Resuelto | Las dos filas de F8 ya se distinguen. |
| B6 | Resuelto | F1 dice las dos cosas. Lo comprobé en `src/team_bar.py:192`, que exige los 30 cambios. |

## ¿Los cambios metieron errores nuevos o algo sin declarar?

No encontré errores nuevos en el cálculo, ni cambios sin declarar.

- **Mismo cálculo que antes:** pasé los mismos mundos por el código viejo y el nuevo, en 4 casos de 1,000 mundos. Los conteos y los percentiles salen idénticos.
- **Número de casos:** 70 + 30 + 8 = 108, correcto.
- **El programa completo funciona:** lo ejecuté con los 108 casos y pocos mundos (2,000 y 1,000), en una carpeta temporal. Para esa prueba bajé a 20 el mínimo de mundos que deciden. Escribió los cuatro archivos, y `tables.md` y `decision.json` dicen lo mismo.
- **Esa prueba no adelanta el resultado:** tiene muy pocos mundos.
- **Información del futuro, costos, unidades y seguridad:** sin problemas nuevos. No hay claves ni datos de mercado, y todo está en inglés.
- **Sellos:** 136 entradas, 0 problemas. La carpeta quedó limpia.

## ¿F6, punto 6, choca con las secciones 13 y 14?

**Sí, en parte (C1).** Choca con PF9 y OD3 en el veredicto y la etiqueta. No choca con PF7, PF8, OD5 ni OD6. Lo demás del punto está bien: el percentil nuevo se fija antes de la tarjeta, y el código que la califica lo recibe con pruebas antes de sellarla.

## Los 13 errores plantados que habían sobrevivido

El control sin cambios pasa (25 pruebas). **Se atrapan los 13:**

| Error | Lo atrapa |
|---|---|
| Repetir el mismo bloque de azar | `test_blocks_and_stages_have_their_own_worlds` |
| Buscar y contar con la misma semilla | la misma |
| Quitar las colas gruesas | `test_the_noise_has_fat_tails_and_crises` |
| Quitar la correlación de crisis | la misma |
| Quitar la volatilidad de crisis | la misma |
| Cambiar las memorias | `test_the_numbers_of_the_design` |
| Cambiar las medias | la misma |
| Cambiar la ventaja de 0.20 | la misma |
| No sumar la habilidad en el conteo | `test_the_skill_is_in_the_count` |
| Quitar costos x 2 | `test_the_costs_and_the_best_year_can_stop_a_rule` |
| Quitar los mejores 12 meses | la misma |
| Percentil sin costos | `test_the_percentile_gets_the_costs` |
| Elegir el peor caso por la proporción | `test_the_worst_case_is_that_of_the_upper_end` |

Planté además 7 errores nuevos: se atrapan 2 y sobreviven 5 (C2 y C3).

## Antes de correr

Resolver C1, que es solo texto. Medí el código y no encontré nada en él que impida la corrida.
