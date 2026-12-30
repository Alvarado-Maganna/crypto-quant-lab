# Comprobación corta del commit aba5d5b8a7595eb2afba206982107ee9743393ea (contra 9aa86f349aa9a53c12afb6b6df250602fc7cc026)

Miré solo lo que cambió en `experiments/phase-9-amendment-5.md` y `experiments/phase-9-sealed-list.md`. No edité el repositorio, no abrí precios, no calculé señales y no busqué resultados publicados. `scripts/check_seals.py`: 136 entradas, 0 problemas. No corrí la suite de pruebas.

**Veredicto: aprobar. 0 STOP, 0 altos, 0 medios, 6 bajos.** Los 14 hallazgos de antes están resueltos; M1 y M3 dejan detalles bajos. Ningún bajo cambia un número ni una decisión.

## Lo que no quedó del todo exacto

- **La lista dice "All" donde la fuente dice "Most"** (B2).
- **La lista dejó de nombrar EFA,** un fondo de países desarrollados que la tarjeta 39 ya usó y que toca a 2-7 (B3).
- **Dos frases nuevas se pueden leer de dos maneras:** cuándo queda fija la nota de 6-12 (B1) y qué mundos llevaría una medición nueva de 2-4 (B4).

## Hallazgos bajos

**B1. "Nothing of the note changes after the count" es más flojo que la frase de arriba.** `experiments/phase-9-sealed-list.md`, sección 6-12, "Still open, and how it is closed".
- La nota fija sus puntos antes de abrir precios de SPY o del índice y antes de calcular la señal. Eso ya cierra las elecciones.
- Pero la frase en negritas nombra solo el conteo. Alguien podría decir que entre abrir precios y contar aún se puede cambiar.
- La clasifico baja porque esa lectura contradice la frase anterior, que es la regla.
- **Arreglo:** "Nothing of the note changes once it is committed."

**B2. "All were read in summaries or extracts" no es exacto.** Misma lista, "Already seen", primer punto.
- `experiments/phase-8-sealed-list.md` dice "**Most** were read in summaries or extracts". La fila 10 de esa lista viene de un repositorio público.
- "None was verified" sí es correcto.
- **Arreglo:** cambiar "All" por "Most".

**B3. "Already seen" está incompleto en tres detalles.** Misma sección.
- **EFA:** la tarjeta 39 también lo usó. Es la clase "Developed markets outside the U.S.", emparentada con los países de 2-7. La versión anterior decía "SPY and other broad funds"; la nueva solo nombra SPY. La enmienda sí conserva "other broad funds".
- **Fechas de SPY:** marzo de 2007 es el primer mes calificado. La tarjeta cargó precios desde el 2006-02-28, y la auditoría desde el 2006-01-03.
- **Miradas al S&P 500:** falta una de las que declara la sección 2 de `experiments/39_trend_seven_markets.md`: la ventaja de algunas carteras sobre el índice, de 2000 a 2024.
- **Arreglo:** "card 39 used SPY and other broad funds, EFA among them, graded from March 2007 (prices from 2006)", y agregar la mirada que falta.

**B4. E4 no dice si los mundos de hoy siguen contando en una medición nueva.** `experiments/phase-9-amendment-5.md`, E4.
- Pide mundos "measured from facts about real crises", con reglas revisadas y escritas antes. Eso cierra repetir la semilla.
- No aclara si esos mundos se suman a los actuales o los reemplazan. Reemplazar el mundo "year", el que hoy decide, podría hacer pasar a 2-4.
- También llama "new measurement" a otra calificación, que la frase anterior ponía como un camino aparte, igual que "more years".
- **Arreglo:** "If a world of today is taken out, the new design says why before it runs."

**B5. La lista ya no menciona los puntos pendientes de `src/basket_grade.py`.**
- La nota de ajustes (`experiments/phase-9-m5-settings-note.md`) dice que el dueño confirmó que se resuelven antes de la tarjeta de 2-7.
- Quitarlos de la lista es correcto en el fondo. Un punto trata de una ventana posterior que empieza en el primer mes calificado; el otro, de una canasta sin pesos iguales. 2-7 no tiene ninguno de los dos casos.
- No es una contradicción, pero conviene que la nota lo diga cuando entre en `append_only`.

**B6. La nota de 6-12 también debería decir cuándo se publica el rendimiento de las letras.** Misma lista, "Still open".
- El texto cuida la publicación de las ganancias, pero no la de las letras.
- El dato del último día del mes podría salir en la fuente después de la siguiente apertura (conocimiento general, no comprobado aquí). Usarlo sería mirar un poco al futuro.
- La regla "In doubt, the choice that knows less" ya empuja a la opción segura. Basta con decidirlo en la nota.

## Respuestas a las preguntas

### 1. ¿Está resuelto cada hallazgo?

| Hallazgo | Estado |
|---|---|
| M1, elecciones abiertas de 6-12 | Resuelto. Nombra SPY y el índice, y agrega los tres puntos que faltaban. Queda B1 |
| M2, 2-4 con otra semilla | Resuelto. Prohíbe otra semilla y más mundos, y declara el 14.7 %. Queda B4 |
| M3, resultados ya leídos | Resuelto en lo que importa. Quedan B2 y B3 |
| M4, precios ya abiertos | Resuelto |
| B1, historia del 10 % | Resuelto |
| B2, segundo grupo | Resuelto |
| B3, probabilidad con dos ideas | Resuelto. 21.6 %, "about 22 %" |
| B4, cifra de 6-12 que nadie repitió | Resuelto |
| B5, N puede ser menor | Resuelto |
| B6, G3 de la enmienda 4 | Resuelto |
| B7, código con percentil 99 | Resuelto. `src/doors.py` tiene 95 y `src/basket_grade.py`, 90 |
| B8, cómo eligieron los autores de 2-7 | Resuelto. Coincide con su hoja |
| B9, "median 30 to 46" | Resuelto. 51.8 %, "only 52 %" |
| B10, fuente de precios | Resuelto |

### 2. ¿Hay frases nuevas inexactas o que contradigan otro texto?

**Contradicciones de reglas o cifras: ninguna.** Lo inexacto está en B2 y B3. Comprobé contra sus fuentes:
- las horas del 10 % (20:22 y 12:21) y del 15 % (12:58);
- 14.7 y 15.34 %, que son los dos extremos superiores con percentil 99, así que se comparan bien;
- 9.9 % para 2-7;
- DTB3 desde 1954 y DGS3MO desde 1981, con sus bases;
- la condición de cero o menos de G3;
- las lecturas propias que usó el estudio de 6-12.

### 3. ¿Se podría elegir algo después de ver un precio, una señal o un conteo?

- **6-12: no, si se lee la regla completa.** Todo se fija en una nota revisada, antes de abrir precios y de calcular la señal. Se elige por lo que existe y por fidelidad a la hoja, nunca por el resultado ni por el número de cambios. B1 quita la única lectura floja.
- **2-7: no encontré nada en la regla.** Mercados, 54 y 36 meses, pesos, empates y primera compra están fijos.
- **Las dos:** la fuente de precios se elige en la auditoría, ya con los precios a la vista, pero por lo completa que es y por sus dividendos y divisiones, nunca por un rendimiento. Los meses solo cambian si la auditoría obliga, y la tarjeta dice por qué.

### 4. ¿Está claro qué es una medición nueva para 2-4?

**Sí en lo principal.**
- **No es nueva:** los mismos mundos con otra semilla o con más mundos. La corrida única decide.
- **Sí es nueva:** mundos medidos con hechos de crisis reales, u otra calificación. La razón no puede ser el resultado, y se revisa y escribe antes de correr.
- **Aparte:** tener más años de datos también podría traerla de vuelta.
- **Falta** el detalle de B4.

## Qué implican las decisiones del dueño

- **[owner] 2-7 se queda en 99 y no en 97.5:** es más estricto y pierde cerca de 1.3 puntos de las buenas.
- **[owner] No calificar los meses de llenado de 2-7:** la favorece, y está declarado.
- **Límite de 15 % para la puerta abierta:** permite correr a 6-12 y 2-7. Con sus cifras, si ninguna tuviera ventaja, al menos una pasaría cerca de 22 % de las veces en los peores mundos (derivado, como si fueran independientes). Solo abre papel y, después, dinero pequeño.
- **2-4 no se repite para que pase:** queda fuera de esta fase por 0.34 puntos, aunque una comprobación anterior dio 14.7 %. El texto lo dice de frente.

## Lo que está bien

- La enmienda declara los datos en contra: el 10 % que el dueño había fijado antes, el 14.7 % y la cifra de 6-12 que nadie repitió.
- La lista avisa que las dos ideas pueden terminar en "not evaluable".
- No hay claves, datos de mercado ni rutas personales. Todo está en inglés.

## Veredicto

**Aprobar.** No hay nada que impida sellar. Los seis bajos son opcionales. Si se toca una sola frase antes del sello, que sea la de B1.
