# Revisión del diseño y código del estudio de "lo que cayó" (commit d437851a67463e1ecc9bd46fccf23154afb980b3)

Solo datos inventados. No edité nada del repositorio ni hice la corrida completa. Corrí casos chicos con semilla raíz 1 y con una mía, en copia temporal.

**Veredicto: pedir cambios. Ningún STOP. 2 altos, 5 medios, 6 bajos.** El cálculo es correcto. Lo que falta está en los mundos, el texto y las pruebas.

## Lo que hay que saber primero

- **6-12 va a esperar, y lo deciden mundos que se parecen poco a su hoja** (A1).
- **2-7 queda casi a cara o cruz entre "99" y "espera"**, y falta un mundo que lo empeora (A2).

## Hallazgos

### Altos

**A1. 6-12: el peor mundo casi nunca cambia tanto como la regla de la hoja, y el diseño no lo dice.** `experiments/phase-9-fallen-design.md`, F3 y F6; `src/fallen_bar.py:24`.
- La hoja da 29 operaciones en 31 años, unos 31 meses con cambio en 33 años.
- Con memoria 0.99 y correlación -0.9, la mediana es de **11** cambios, y solo el 6 % de los mundos llega a 30 (medido).
- F3 dice que la memoria real no se ha medido. Es cierto, pero no menciona ese dato, que ayuda a distinguir entre memorias.
- El resultado depende de la memoria. Peor caso de cada una con correlación -0.9, puerta abierta, código del repo, raíz 1, 10,000 mundos por caso, estimación puntual en %:

| Memoria | Llegan a 30 cambios | 95 | 97.5 | 99 | Percentil que probablemente quedaría |
|---|---|---|---|---|---|
| 0.99 | 4 a 6 % | 24.9 | 17.4 | 10.9 | ninguno |
| 0.97 | 6 a 9 % | 17.0 | 11.6 | 6.4 | 99 |
| 0.90 | 25 a 29 % | 8.6 | 5.5 | 3.0 | 95 |

- La última columna es una estimación mía con estos casos chicos.
- Esto no prueba que 0.99 sea imposible. La señal real puede ser muy lenta y tener además ruido corto.
- **Arreglo:** no quitar mundos ahora, porque sería ablandar la regla después de ver el piloto. Antes de correr:
  1. Escribir en F3 el dato de la hoja y que el peor mundo es una elección prudente.
  2. Guardar y mostrar la mediana de meses con cambio de cada caso.
  3. Mostrar el resultado por memoria, solo como información.
  4. Que el dueño confirme que acepta que 6-12 espere por esos mundos.

**A2. 2-7: falta la media de 1.2, que deja pasar más.** `src/fallen_bar.py:27`, F2.
- M1 usó medias de 0 a 1.2 (T5 de `experiments/phase-9-m1-design.md`). Aquí se toma su límite del 10 %, pero las medias llegan solo a 0.9, y F2 no dice por qué.
- Con mi código, 4,000 mundos por caso, "vols" con crisis, puerta abierta:

| Media | 95 | 97.5 | 99 |
|---|---|---|---|
| 0.9 | 14.7 % | 12.0 % | 9.8 % |
| 1.2 | 15.2 % | 12.2 % | **10.4 %** (error 0.7) |

- Con 20,000 mundos, la proporción tiene que ser de cerca de 9.6 % o menos para que el extremo superior no pase de 10 %. La diferencia entre 0.9 y 1.2 está dentro del ruido, pero el caso está justo en el borde.
- **Arreglo:** agregar 1.2, al menos a 2-7, que solo puede endurecer la puerta. O escribir antes de correr por qué se deja fuera. Una media de 1.2 al año es alta para países, así que el dueño puede descartarla con esa razón.

### Medios

**M1. F8 no dice cuándo se fijaron los 20,000 mundos de 2-7.** F8 declara los 60,000 de 6-12, pero no pone los 20,000 en ninguna de sus dos listas.
- Importa: el piloto dio 9.4 % (10.4 %) con 4,000 mundos, o sea "ninguno". La misma proporción con 20,000 daría cerca de 9.8 % arriba, o sea "99".
- M1 y el estudio de cortos también usaron 20,000, así que hay una razón normal para ese número.
- **Arreglo:** una frase que diga cuándo y por qué se fijó, y que el resultado de 2-7 está en el borde.

**M2. F6 no dice qué pasa en la tarjeta con el resultado.** F6, puntos 1 a 4.
- Si "indications" queda sin percentil, F6 quita la etiqueta, pero PF9 da el veredicto "confirmed" a quien cumpla sus condiciones con 90. Podría salir "confirmed" sin etiqueta.
- El 95 está fijo en `src/doors.py:21`, y PF9 y OD2 fijan 90 y 95. No se dice dónde se aplicaría un 97.5 o un 99, ni si la lista sellada basta para endurecer lo que dice el protocolo.
- Tampoco se dice qué haría volver a una idea que espera.
- **Arreglo:** escribir el veredicto y la etiqueta en ese caso, qué documento da fuerza al percentil nuevo, que el código de la tarjeta lo reciba con pruebas, y qué la haría volver.

**M3. Las pruebas dejan pasar 13 de 30 errores plantados.** `tests/test_fallen_bar.py`. El código actual está bien en los 13 puntos. Sobreviven:
- **Repetir el mismo bloque de azar** (`stream(root, i, 2, 0)`): 60,000 mundos serían 1,000 repetidos, con un intervalo falso. Es el más grave.
- Quitar las colas gruesas, la correlación de crisis o la volatilidad de crisis.
- Cambiar la lista de memorias, la de medias o la ventaja de 0.20.
- No sumar la habilidad en el conteo, o buscar y contar con la misma semilla.
- Quitar la condición de costos x 2 o la de los mejores 12 meses.
- Calcular el percentil sin costos, o elegir el peor caso por la proporción y no por el extremo superior.
- **Arreglo:** una prueba de que dos bloques dan mundos distintos y de que las etapas 1 y 2 usan semillas distintas; comparar `SIGNALS`, `MEANS` y `GAIN` con el diseño; medir curtosis, volatilidad y correlación en meses de crisis; un caso donde solo falle cada condición.

**M4. Los "buenos" casi no pueden mostrar qué cuesta subir el percentil.** `src/fallen_bar.py:90,100`, F5.
- La habilidad se suma justo donde la regla ya tiene su dinero. Al mover la tabla en el tiempo se pierde, así que su percentil sale casi siempre muy alto.
- Medido: en 6-12 se reconoce 95.5 % con 95 y también 95.5 % con 99. En 2-7 baja de 67.1 a 64.1 %.
- La tabla parecerá decir que endurecer no cuesta nada.
- **Arreglo:** decirlo en F5 y junto a la columna de `tables.md`. O agregar, solo como información, una habilidad que acierte parte del tiempo.

**M5. Si algo falla al final, se pierde toda la corrida.** `scripts/run_fallen_bar.py:62-68`.
- La carpeta se crea antes de llamar a `choose`, que puede lanzar un error. Quedaría vacía, sin resultados, y su existencia impide volver a correr. Es poco probable, pero la corrida es única.
- **Arreglo:** guardar primero los casos y después calcular la decisión y las tablas.

### Bajos

- **B1. SciPy no se registra.** `src/fallen_bar.py:14` lo usa, no está en `requirements.txt` y `run.json` no lo guarda (`scripts/run_power_map.py:123`). Ya pasó en el estudio anterior. Arreglo: fijar la versión y guardarla.
- **B2. "The rule of the sheet, exact" es demasiado** (F3). La hoja compra cada parte y la mantiene 36 meses. El código la devuelve a pesos iguales cada mes, así que vuelve a comprar lo que cae. "Limits" solo habla de la deriva entre dos meses. Arreglo: decirlo.
- **B3. 16 mercados y no 18** (F2). La hoja dice 18. La razón está en `experiments/phase-9-m5-settings-note.md` (Noruega y Dinamarca tienen poca historia). Arreglo: citarla.
- **B4. "Every world" contra 1,000 mundos** (F6, puntos 1 y 5). Un caso con menos de 1,000 no decide, y no se avisa en la decisión. Arreglo: nombrar esos casos en la tabla de la decisión.
- **B5. Rótulo confuso en F8.** "Over all the worlds" (2.6 %) sí exige los 30 cambios, y el "4.5 to 7.3 %" de abajo no. Arreglo: aclararlo en la fila.
- **B6. F1 compara cifras que se cuentan distinto.** El 21.45 % no exige 30 cambios y el 4.9 % sí. F1 avisa solo de lo primero. Arreglo: decir las dos cosas.

## Respuestas a tus preguntas

**¿El código hace lo que dice F2 a F7?** Sí. Hay 88 casos (56 + 24 + 8), y las semillas, bloques, escalera y regla de decisión coinciden.

**¿Usa información del mes que opera o de después?** No encontré nada. En 6-12, la señal que cierra el mes t opera el t+1. En 2-7, los 54 meses terminan antes del mes operado. Solo la habilidad de los "buenos" usa la media de toda la tabla, y eso no afecta la decisión.

**¿La regla de 2-7 y el umbral de 6-12 son los de sus hojas?** Sí, con las salvedades B2 y B3. El umbral es el percentil 10 desde enero de 1962, con el dato del mes incluido.

**¿Meses, ventana posterior y N?** Correctos:

| Idea | Meses | Ventana posterior | N |
|---|---|---|---|
| 6-12 | 394 (feb 1993 a nov 2025), tras 372 de señal previa | 299 (desde ene 2001) | 29 + 2 = 31 |
| 2-7 | 267 (desde sep 2003) | 203 (desde ene 2009) | 31, el mínimo posible |

**¿Las calificaciones son las de OD2 y PF9?** Sí: DSR, percentil estrictamente por debajo, desplazamientos de 12 a T-13, costos x 2, mejor bloque de 12 meses, canasta y ventana posterior. Son datos mensuales y sin deriva, como está declarado.

**Repetición con código mío**, sin importar nada del repo. Puerta abierta con 95 / 97.5 / 99, en %:

| Caso | Mi código | Código del repo, raíz 1 |
|---|---|---|
| 6-12, 0.99/-0.9, fat, 0.3 | 26.0 / 20.4 / 12.8 | 25.8 / 19.0 / 11.2 (40,000 mundos) |
| 6-12, 0.97/-0.9, crisis, 0.3 | 6.8 / 4.0 / 2.3 | 4.8 / 3.1 / 1.2 |
| 2-7, equal, fat, 0.6 | 11.2 / 9.4 / 7.5 | 10.5 / 8.5 / 7.1 |
| 2-7, vols, fat, 0.9 | 12.7 / 10.4 / 8.6 | 12.8 / 10.7 / 8.9 |
| 2-7, vols, crisis, 0.9 | 14.7 / 12.0 / 9.8 | 13.6 / 11.2 / 9.0 |
| 2-7, unequal, crisis, 0.9 | 0.3 / 0.2 / 0.2 | 0.3 / 0.3 / 0.2 |

Las diferencias caben en el ruido. La segunda fila es la más separada, cerca de 2 errores estándar, con unos 1,000 y 650 mundos que cuentan.

También repetí el piloto de F8: **las cifras de 6-12 con 30 cambios y las de 2-7 (con N = 35) salen idénticas**, extremos superiores incluidos.

**¿Es correcto contar solo los mundos con 30 cambios?** Sí, para la pregunta "si esta idea se corre, ¿qué riesgo hay de que pase sin saber nada?". El número de cambios se conoce antes, solo con la señal.
- **Qué se pierde así:** son pocos mundos y un grupo especial. La señal contiene el precio, así que llegar a 30 cambios no es independiente de los rendimientos. Además, el 10 % de M1 se eligió contando todos los mundos, y aquí el mismo número es más exigente.
- **Qué se pierde de la otra forma:** los mundos que nunca se correrían diluyen el riesgo. 6-12 pasaría con 2.6 % sin que la puerta fuera buena.
- La forma de contar decide por sí sola el destino de 6-12, y se confirmó después de ver el piloto. F8 lo declara con honestidad.

**¿Los mundos y señales de 6-12 son razonables?** En parte (A1).
- **Falta, y deja pasar más:** memoria 0.995, con 31.2 / 24.3 / 14.8 %. No cambia la decisión esperada.
- **Falta, y es más parecido a la hoja:** señal lenta con ruido corto. Con memoria 0.99 y ruido de 0.2, la mediana es de 23 cambios y pasa 7.7 a 8.3 % con 95.
- **Sobra o es dudoso:** ninguno es imposible. La memoria 0.90 parece rápida para una señal de valor (juicio mío). "Unequal" en 2-7 casi nunca pasa (0 a 0.3 %), así que no decide nada, pero no estorba.
- En 2-7 probé también correlación de 0.5 y 0.85 y grupos de países. Ninguno pasa claramente más que el peor mundo del diseño.

**¿F6 está completa?** La regla mecánica sí. Faltan las consecuencias (M2) y los casos que no deciden (B4).

**¿F8 es clara?** Casi: es honesta y sus cifras se repiten. Falta M1 y aclarar B5. En la pregunta del dueño, con seis veces más meses, repetí dos de los cuatro casos con 1,000 mundos: 87 y 99 % llegan a 30 cambios, y de esos pasa 6.7 y 4.4 %. Es compatible con lo escrito.

**¿Las pruebas atrapan errores plantados?** 17 de 30 (M3). El control sin cambios pasa. Atrapan bien usar el mes que se opera, el umbral, comprar los mejores, contar sobre todos los mundos y decidir sin el extremo superior.

## Sin hallazgos

- Fuga de datos entre entrenamiento y prueba: no aplica, no se ajusta nada.
- Costos: 0.34 % por lado, primera compra incluida y x 2.
- Seguridad: sin claves ni datos de mercado en el commit.
- Todo está en inglés, y las 17 pruebas del estudio pasan en la copia.

## Antes de correr

Resolver A1 y A2 (los decide el dueño), M1, M2 y M5, y la prueba de bloques repetidos de M3. El resto puede ir en el mismo commit.
