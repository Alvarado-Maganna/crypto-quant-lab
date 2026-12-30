# Revisión de la enmienda 5 y de la lista sellada (commit ebd52ed9e4311feef8be8a23be0b79278d7c1836)

Archivos: `experiments/phase-9-amendment-5.md` y `experiments/phase-9-sealed-list.md`. No edité nada, no abrí precios, no calculé señales y no busqué resultados publicados. Corrí `scripts/check_seals.py`: 136 entradas, 0 problemas. No corrí la suite de pruebas.

**Veredicto: pedir cambios. 0 STOP, 0 altos, 4 medios, 10 bajos.** Todos se arreglan con texto. Las cifras, los meses, los mercados, los costos y N están bien.

## Lo que hay que saber primero

- **La señal de 6-12 todavía tiene puntos abiertos,** y se podrían cerrar después de ver precios del índice (M1).
- **2-4 espera por 0.34 puntos.** El texto no impide repetir la misma medición con otra semilla hasta que pase (M2).
- **Faltan declaraciones** sobre lo que el laboratorio ya había visto (M3 y M4).

## Hallazgos medios

**M1. 6-12: quedan elecciones abiertas y el candado solo nombra a SPY.** `experiments/phase-9-sealed-list.md`, sección 6-12, "Rule", "Readings of ours" y "Fixed by the audit".
- La auditoría fija sus puntos "before any price of SPY is opened". Pero la señal usa el precio promedio del S&P 500, que es casi el mismo precio. Se podría ver el índice y después elegir.
- Faltan por decidir, o por nombrar entre lo que decide la auditoría:
  - **Qué significa "one month old".** La lista lo marca como lectura propia, pero no dice cuál es esa lectura.
  - **El tipo de ganancias** (las reportadas u otras).
  - **La base del rendimiento de las letras.** `DTB3` va a descuento y llega a 1954. `DGS3MO`, la serie del efectivo, usa otra base y empieza en 1981 (`experiments/phase-9-m4-data-inventory.md`, sección 2).
- Se esperan unos 31 meses con cambio y hacen falta 30. Estas elecciones pueden mover ese conteo, y el texto no dice que después de contar ya no cambian.
- **Cambia:** una regla, y quizá la decisión de correr o no.
- **Arreglo mínimo:** escribir "before any price of SPY **or of the index** is opened, in a committed note, and nothing of it changes after the count". Agregar a esa lista los tres puntos de arriba. En la nota, elegir por disponibilidad y fidelidad a la hoja, nunca por el resultado ni por el número de cambios.

**M2. 2-4 podría volver solo con cambiar la semilla.** `experiments/phase-9-amendment-5.md`, E4.
- Volvería con "a new measurement with its rules written before". Eso permite, leído al pie de la letra, repetir los mismos mundos con otra semilla.
- No es teoría. La corrida dio 15.34 % con percentil 99. La comprobación anterior, con otra semilla y también 20,000 mundos, dio **14.7 %**, que sí pasa (`experiments/review-phase-9-strong-design-check-f9.md`, pregunta 2). La enmienda no menciona ese 14.7 %.
- La enmienda dice que el límite no se mueve. Repetir hasta pasar tendría el mismo efecto.
- **Cambia:** puede cambiar la decisión de 2-4 en el futuro.
- **Arreglo mínimo:** agregar a E4: "The same worlds with another seed, or with more worlds, are not a new measurement. An earlier check with another seed gave 14.7 %; the single run decides."

**M3. Falta la lista de resultados ya leídos que pide el protocolo.** `experiments/phase-9-sealed-list.md`, tercer párrafo.
- PF1 dice: "the results that the authors had read are listed in the sealed list". Esta lista no los enumera ni dice dónde están.
- Tampoco nombra:
  - **Las miradas al S&P 500** que declara `experiments/39_trend_seven_markets.md`, sección 2: su promedio anual de 10 años, una tabla por año de 2019 a 2025 que puede incluirlo, y su promedio de 1998 a 2011. Tocan a 6-12, cuyo único mercado es ese.
  - **Los parientes ya leídos:** rotación de sectores por CAPE (`experiments/phase-8-sealed-list.md`, fila 12) y Asness, Moskowitz y Pedersen sobre "value" (el mismo archivo, y A1 de `experiments/phase-9-m4-bench-list.md`). 6-12 y 2-7 siguen marcadas "Blind" en `experiments/phase-9-m4-finalists.md`.
  - **La pista de 6-13,** que ya sumó 1 al contador. Sale del mismo estudio que 6-12.
  - **Los 4 resultados dudosos de OE1.** R3 pide que la tarjeta muestre también su DSR con ellos.
- **Cambia:** ningún número ni regla. Cambia qué tan "nuevas" parecen las dos ideas.
- **Arreglo mínimo:** un párrafo "Already seen" con esos puntos y enlaces a `experiments/phase-8-sealed-list.md`, `experiments/trial-counter.md` y la sección 2 de la tarjeta 39.

**M4. La enmienda dice algo que no es exacto sobre los precios.** `experiments/phase-9-amendment-5.md`, primer párrafo.
- Dice "before any price of the four ideas was opened". La tarjeta 39 ya abrió SPY, de marzo de 2007 a noviembre de 2025. SPY es todo el mercado de 6-12, uno de los 16 de 2-7 y uno de los cinco de 2-4. También abrió IEF, el fondo de bonos de esa clase.
- La lista sí lo dice bien: "for this phase", y avisa de SPY.
- **Cambia:** ningún número, pero esa frase sostiene la honestidad de la enmienda.
- **Arreglo mínimo:** "before any price of the four ideas was opened **for this phase** (card 39 had already used SPY and other broad funds)".

## Hallazgos bajos

- **B1. Falta un dato en E1.** El dueño fijó el 10 % por escrito el 28 a las 20:22, antes de las cifras de ese estudio. Lo repitió el 29 a las 12:21 y lo subió a las 12:58, 37 minutos después (`experiments/phase-9-strong-design.md`, S1). E2 solo dice que era "a round number". Conviene una frase.
- **B2. E1 no limita bien el alcance.** "Open door: 15 %" parece general. Agregar que no toca al segundo grupo, cuya puerta se eligió con 10 % (`experiments/phase-9-short-design.md`, V5). Hoy no cambia nada: el grupo "slow", con 17.18 %, esperaría igual.
- **B3. El 48 % es para cuatro ideas, y solo corren dos.** Con 12.51 y 10.35 %, la probabilidad de que pase al menos una sin ventaja es de cerca de 22 % (derivado, como si fueran independientes).
- **B4. E3 no dice que la cifra de 6-12 con crisis de 12 meses (3.9 %) no la repitió ningún revisor.** Solo aclara lo que obtuvo para 2-7.
- **B5. N puede ser menor.** "N is 33 for 2-7, or more". Si 6-12 se lee y no corre, sería 32. Agregar "or less if an earlier run does not happen".
- **B6. Falta G3 de la enmienda 4.** La lista no dice que la lectura del estudio, justo antes de la tarjeta, puede detener una idea si su ventaja es cero o menos.
- **B7. Los "pending points" de `src/basket_grade.py` son de 1-2, no de 2-7** (la nota de ajustes lo explica en la decisión 6). Lo que sí falta para las dos tarjetas es que el código reciba el percentil 99: hoy `src/doors.py` tiene fijo 95 y `src/basket_grade.py`, 90. E3 lo pide y la lista no lo repite.
- **B8. Falta decir que los autores de 2-7 eligieron sus 54 y 36 meses comparando todas las combinaciones en los mismos datos.** Está en su hoja y es evidencia en contra.
- **B9. "Median 30 to 46 months" suena más seguro de lo que es.** En el mundo con mediana de 30, solo 51.8 % llega a 30 cambios, así que 2-7 también podría quedar "not evaluable".
- **B10. No se dice cómo se elige la fuente de precios de los fondos.** La lista de la fase 8 decía "by completeness", nunca por rendimiento. Conviene repetirlo.

## Respuestas a las preguntas

### 1. ¿Cada cifra coincide con su fuente?

**Sí.** Comprobé:

| Cifras | Resultado |
|---|---|
| Tabla de E3 y porcentajes de "buenos" | Iguales a los dos `tables.md` |
| Punto de equilibrio: 15, 6.7 y 25.7 %; cerca de 8 % para "indications" | Correcto |
| 48 y 34 % | Correcto |
| 394, 299, 267 y 203 meses | Correcto, recontados |
| Fechas de los estudios y de los fondos | Iguales a la nota de ajustes y al inventario |
| Commit de las 14:08 | Correcto |

**Descansan solo en la palabra del autor o del dueño:**
- La hora de las 12:58 y lo que el dueño sabía entonces. La enmienda lo dice para la hora.
- 3.9 % de 6-12 con crisis de 12 meses.
- 10.4 % de 2-7 con esas crisis. El revisor obtuvo 9.9 %, parecido pero no igual.
- Que nadie que elige leyó los resultados publicados.

**Son supuestos:** 60 % de buenas reconocidas, 20 buenas de cada 100 y el costo de 0.34 %. La enmienda marca "ASSUMED" cuántas ideas son buenas, y la lista marca el costo. El 60 % no lleva marca.

**Es estimado:** los 31 meses con cambio de 6-12, que salen de las 29 operaciones de su hoja.

### 2. ¿Las reglas son las de sus hojas?

**Sí, las dos.**
- **6-12:** mismo spread, percentil 10 desde enero de 1962 y mismo sentido. Las lecturas propias están marcadas, pero "one month old" no se explica. Lo que queda abierto está en M1.
- **2-7:** 54 meses, cinco mercados, 36 partes. El peso (partes vivas / 180) es correcto y suma 1. Están marcados el regreso mensual a pesos iguales, los 18 países sin comprobar y la salida de Noruega y Dinamarca. No encontré nada que permita elegir después de ver un precio, salvo B10.
- Ninguna de las dos reglas mira el futuro: deciden con cierres de fin de mes y operan en la siguiente apertura. En 6-12, el riesgo real son las ganancias aún no publicadas. La lista lo reconoce y, en la duda, usa la fecha que sabe menos.

### 3. ¿Mercados, meses, ventanas, costos, contador y N?

**Correctos.**
- Las ventanas posteriores empiezan después del último dato de cada estudio y pasan de 10 años.
- El costo es el de PF5, también al doble.
- El contador está en 29. N = 31 y 33 son correctos si las dos se leen y corren (B5).
- No usar el tope de volatilidad cumple OD1.

### 4. ¿Tiene todo lo que pide B1 de la enmienda 2?

**Casi.**
- Están: regla, mercados, pesos, costos, ventana posterior, primer y último día, que corren solas y sin equipo, el orden y las que esperan con su razón. Los ensayos y la cola ya existen.
- Falta cerrar la regla exacta de 6-12 (M1). Lo de PF1 es aparte (M3).

### 5. ¿Es honesta la enmienda? ¿Contradice algo?

**Sí es honesta en lo principal.** Dice que la puerta se hizo más fácil, que fue después de ver un resultado, quién lo decidió, cuándo y qué ideas cambian. También admite que choca con la frase de `CLAUDE.md` sobre umbrales. Faltan B1, M2 y M4.

**Contradicciones:**
- **Protocolo:** ninguna. OD2 y PF9 no cambian, y el 99 solo endurece.
- **`CLAUDE.md`:** el choque está declarado. Ese archivo dice que las enmiendas ganan, salvo contra las reglas del laboratorio, y esta frase no está entre ellas.
- **F6 de `experiments/phase-9-fallen-design.md`:** la cambia a propósito (10 %, "espera" y "Nothing here makes a door easier") y dice que gana sobre ese texto. El punto 6 se respeta.
- **S6 de `experiments/phase-9-strong-design.md`, el plan y las enmiendas 1 a 4:** sin contradicción.

### 6. ¿2-3 y 2-4 esperan como decidió su estudio?

**Sí.** Ningún percentil bastó: 37.58 y 15.34 % con 99. No corren en esta fase y sus datos no se abren. Lo que las haría volver está escrito, pero es demasiado abierto para 2-4 (M2).

### 7. ¿Qué declaraciones faltan?

- **Ideas activas:** M3, M4 y B8. Las dos miradas accidentales de los ayudantes sí están.
- **Ideas que esperan:** la lista no repite que 2-3 y 2-4 son "not blind". Está en `experiments/phase-9-m5-settings-note.md`; basta copiarlo.

### 8. ¿Qué archivos se sellan junto con estos dos?

**Ninguno de los siguientes está sellado hoy:**

| Archivo | ¿Abierto? |
|---|---|
| `experiments/phase-9-fallen-design.md` | No |
| `experiments/phase-9-fallen-bar/`: `cases.json`, `decision.json`, `run.json`, `tables.md` | No |
| `experiments/phase-9-strong-design.md` | No |
| `experiments/phase-9-strong-bar/`: los mismos cuatro | No |
| `experiments/phase-9-m5-settings-note.md` | **Sí.** Ha crecido con notas fechadas |

- La nota de ajustes importa: guarda la elección del dueño, los 267 meses y los mercados. Hay que decidir si se sella entera o entra en `append_only`.
- La enmienda 5 y la lista siguen abiertas hasta resolver los medios.
- En el mismo commit del sello hay que actualizar `experiments/sealed-files.json` y el bloqueo de `.claude/settings.json`.

## Qué implican las decisiones [owner]

- **Límite de 15 %:** deja correr a 6-12 y 2-7, que con 10 % esperaban. Acepta hasta 15 pases por suerte de cada 100 en el peor mundo, y solo permite papel y dinero pequeño.
- **2-7 en 99 y no 97.5:** más estricto. El límite superior baja de 12.51 a 10.35 %, y pierde cerca de 1.3 puntos de buenas.
- **No calificar los meses de llenado:** favorece a 2-7, con 267 meses en vez de 126. Está declarado.

## Lo que está bien

- Los costos, la comparación con la canasta y el azar en el tiempo son los del protocolo.
- La lista prohíbe probar otra versión, ventana, umbral o mercado en la misma historia.
- 6-12 no puede usar "indications" ni "pass", y está escrito.
- No hay claves, datos de mercado ni rutas personales en los dos textos. Todo está en inglés.

## Veredicto

**Pedir cambios.** Antes de sellar hay que resolver M1 a M4, que son frases. Los bajos pueden ir en el mismo cambio. Ninguno obliga a repetir un estudio ni cambia una cifra.
