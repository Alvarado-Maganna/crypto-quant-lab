# Revisión del estudio de "lo que subió" (commit f86ac88cb7ec06c15357ee099ca715d43b86018b)

Solo datos inventados. No edité el repositorio, no abrí ningún precio real y no hice la corrida completa. Usé una copia temporal, con semilla raíz 1 y otras mías. Las rutas son relativas al repositorio.

**Veredicto: pedir cambios. 0 STOP, 1 alto, 1 medio, 6 bajos.** El cálculo es correcto. Lo que falta es un tipo de crisis que puede cambiar la decisión de 2-4.

## Lo que hay que saber primero

- **2-4 se queda con su percentil de hoy solo porque la crisis más larga que se prueba dura 6 meses.** Con caídas de 12 meses y los bonos tranquilos, pasa por suerte hasta un 15 %, y el límite es 10 % (A1).
- **2-3 va a esperar, y eso es firme.** Su peor mundo da cerca de 46 %, muy lejos del 10 %.

## Hallazgos

### Alto

**A1. Falta una crisis más larga que 6 meses, y cambiaría la decisión de 2-4.** `experiments/phase-9-strong-design.md`, S2 y Limits; `src/strong_bar.py`, `CRISES` y `NOISES`.

- El peor mundo de 2-4 es "shelter": 6 meses de caída con los bonos tranquilos. Queda en 8.6 a 9.2 %, cerca del límite.
- Cambié solo el largo y el tamaño de esa crisis: 12 meses a -4 %, con la misma probabilidad de empezar (1/72). Medido con el código del repo, 4,000 mundos por caso, puerta abierta, percentil 95:

| Media de los mercados | "equal" (extremo superior) | "unequal" (extremo superior) | Ventaja de la regla |
|---|---|---|---|
| 0.6 | 5.2 % (5.9) | 6.3 % (7.1) | -0.32 y -0.30 |
| 0.9 | 10.2 % (11.2) | 12.1 % (13.1) | -0.35 y -0.33 |
| 1.2 | **15.4 % (16.5)** | **14.7 % (15.8)** | -0.38 y -0.37 |

- Son mundos de **suerte** sin ninguna duda: la regla pierde contra su canasta por mucho. Según S6, decidirían.
- Subir el percentil no ayuda: con 99 quedan 15.0 % y 14.0 %. Con media 1.2, "indications" también pasa del límite: 10.2 % (11.2) en "equal" con percentil 90.
- Mi propio código, escrito aparte, da lo mismo: 15.0 % y 14.6 % con media 1.2.
- **Por qué importa:** las dos grandes caídas de la bolsa de este siglo duraron más de un año (conocimiento general, no comprobado aquí). La de 2007 a 2009 cae dentro de la ventana de 2-4. S1 dice que se prueban crisis largas y cortas, y "larga" es solo de 6 meses.
- **Lo que hay en contra, para ser justo:** depende de cuán dura sea la crisis. Con bonos tranquilos y 4,000 mundos míos, media 1.2, puerta abierta, percentil 95:

| Crisis | Pasa |
|---|---|
| 12 meses a -3 % | 6.0 % |
| 9 meses a -4 % | 6.8 % |
| 12 meses a -4 %, la mitad de frecuente | 3.4 % |
| 18 meses a -4 %, la mitad de frecuente | 10.1 % |

  Además, solo se pasa del límite con medias de 0.9 o 1.2. Son altas, pero el diseño ya las usa para decidir.
- **Cambia:** un número y, muy probablemente, la decisión de 2-4, de "95 y 90" a "ninguno". No cambia la de 2-3.
- **Arreglo mínimo, antes de correr. El dueño elige uno:**
  1. Agregar al final de la lista de casos (para no mover las semillas de los demás) la crisis de 12 meses a -4 % con bonos tranquilos, para 2-4. Hay que escribir en S8 que se agregó después de ver estas cifras.
  2. No agregarla, y escribir en S8, en Limits y en la tarjeta de 2-4 que su puerta se midió solo con crisis de hasta 6 meses, con estas cifras al lado, y que él lo acepta.
- La pregunta para elegir es si "larga", en S1, incluye caídas de un año. No conviene elegir por el resultado que da cada opción.

### Medio

**M1. El texto no avisa que 2-4 depende del tipo de crisis, y una frase puede confundir.** `experiments/phase-9-strong-design.md`, Limits.

- Dice que el resultado **de 2-3** depende de las crisis. El de 2-4 depende igual o más: también sube a cerca de 20 % si la crisis de 6 meses con bonos tranquilos empieza con probabilidad 1/48 en vez de 1/72 (3,000 mundos míos, media 1.2).
- Dice que si los bonos subieran en la crisis "ayudaría más a 2-4". Es verdad, pero no la vuelve buena. Con bonos a +1 % al mes en la crisis de 6 meses, la ventaja sigue en -0.45 y pasa 9.1 a 9.3 % por suerte. Con 12 meses a -4 % pasa 16.5 %.
- **Cambia:** ningún número ni regla. Cambia lo que el dueño entiende al aceptar la decisión.
- **Arreglo mínimo:** una frase en Limits que diga que el resultado de 2-4 depende del largo y de la frecuencia de las crisis, y que los bonos que suben también dan más pases por suerte.

### Bajos

- **B1.** S8 no dice que 6 meses es casi el punto de empate de 2-3. Con 12 meses a -4 % su ventaja va de +0.08 a +0.18 en los cinco casos que medí, o sea mérito. No cambia la decisión, porque los mundos de 6 meses siguen contando, pero ayuda a entender qué significa "espera".
- **B2.** Cuando una regla empata con su canasta y los mercados pagan mucho, el resto de la calificación casi no estorba. Por eso ningún percentil baja del 10 %. Conviene decir que ese "ninguno" habla de la calificación tanto como de la idea.
- **B3.** La línea entre mérito y suerte cae sobre casos casi iguales. En mi piloto, "unequal, long, 0.9" tiene ventaja +0.007 y es "mérito", aunque pasa 46 %. Quitar esos casos puede dejar fuera pases por suerte. Aquí no cambia nada, porque las otras dos formas de contar dan lo mismo.
- **B4.** S5 habla de "los dos mundos que decidieron" en el estudio anterior. Son tres: "indications" de 6-12 la decidió la media 0.6. También es de suerte (-0.047, medido), así que la conclusión se mantiene.
- **B5.** Una prueba no atrapa un error pequeño: el arranque de la memoria de los "buenos" (`src/strong_bar.py`, línea de `news[:, 1:]`). Solo toca los primeros meses y no decide nada.
- **B6.** Faltan "short" y "rebound" con bonos tranquilos. Los medí: pasan 0.6 a 1.4 %, así que no cambian nada. Basta una frase.

## Respuestas a las preguntas

**1. ¿El código hace lo que dicen S2 a S7?** Sí. Escribí por separado los mercados, las reglas y la calificación. Con los mismos mundos (3 casos de 1,000), los pesos son iguales y no hay ni un mundo con calificación distinta.

**2. ¿Algún peso usa el mes que opera, o uno posterior?** No. Lo vi en el código y con mi segunda versión de las reglas. La prueba del repo también atrapa ese error cuando se planta en 2-4.

**3. ¿Son las reglas de las hojas 2-3 y 2-4?** Sí. Los meses están bien (320 y 231), la ventana posterior de 2-4 también (191), y 2-3 no tiene. N = 31 es correcto: contador en 29, más una lectura y una corrida.

**4. ¿La calificación es la de OD2 y PF9?** Sí, con datos mensuales, y eso está dicho. Medir "indications" de 2-3 sin la ventana posterior es correcto y prudente: esa condición solo puede quitar pases. Lo comprobé en "equal, long, 1.2" con percentil 99. Sin ventana pasa 36 %, con una de 191 meses 27 % y con una de 120 meses 23 %. Con cualquiera seguiría en "ninguno".

**5. ¿Está bien separado el mérito de la suerte?** Está bien definido y bien medido, con mundos distintos a los del conteo, y en la duda cuenta como suerte. Puede dejar fuera pases por suerte en casos casi empatados (B3), sin efecto aquí. No castiga una ventaja media real. Una regla que solo ayuda en caídas muy largas sí espera, por los mundos de 6 meses (B1).

**6. ¿Son razonables los mundos?** Sí, y no sobra ninguno. Falta uno que cambia la decisión (A1).

**7. ¿S6 está completo? ¿S8 es claro?** S6 sí. S8 dice qué se vio y cuándo. Sus cifras se repiten:

| Cifra | S8 | Mía |
|---|---|---|
| 2-3, abierta, 95, peor mundo | 46.4 % | 46.1 % (código del repo, raíz 1, 3,000) y 43.7 % (mi código, 3,000) |
| 2-4, abierta, 95, peor mundo | 8.4 % | 8.6 y 8.9 % (código del repo, 20,000 y 40,000); 8.7 a 9.3 % (mi código, 8,000 a 40,000) |
| 2-4, "indications", 90 | 5.6 % | 5.6 % (código del repo, raíz 1); 6.1 % (código del repo, 20,000 y 40,000) |
| Pasan con 0 o 1 crisis; con 6 o más | 2 %; 77 % | 2.0 %; 76.1 % |
| Ventaja de 2-3 en "long" | -0.045 a +0.028 | -0.048 a +0.029 |
| Historias juntas, "equal, long" | -0.024 a +0.009 | -0.031 a +0.001 |
| Ventaja de 6-12 y de 2-7 | -0.025 y -0.014 | -0.023 y -0.012 |

Con los mundos de hoy, 2-4 no queda a cara o cruz. Con 20,000 mundos hace falta más de 9.6 % para perder, y el valor real está cerca de 8.9 % (estimado).

**8. ¿Las pruebas atrapan errores plantados?** Sí: 26 de 27. Entre ellos, mirar el futuro, quitar costos, cambiar N o la ventana, repetir mundos entre medir y contar, y cambiar el sentido de mérito y suerte. Se escapó B5. Las 20 pruebas pasan. No corrí la suite completa.

**9. ¿El límite de 10 % se aplica como decidió el dueño?** Sí: se usa el extremo superior del intervalo, en cada mundo de suerte. La diferencia con `experiments/phase-9-fallen-design.md` está explicada con honestidad, y las tablas muestran también la otra forma de contar. Solo falta la precisión de B4.

## Lo que está bien

- Los costos están en la regla, en la canasta y en la prueba de costos dobles.
- La decisión está escrita antes y es mecánica. Los casos se guardan antes que las tablas.
- El corredor se niega si la carpeta no está limpia, si el commit no es el esperado o si ya hay resultado.
- No hay claves ni datos reales en el commit. Todo está en inglés.

## Veredicto

**Pedir cambios.** Antes de la única corrida hay que resolver A1, que puede cambiar la decisión de 2-4, y agregar la frase de M1. Los bajos pueden ir en el mismo cambio de texto.

Límites de esta revisión: mis casos tienen de 2,000 a 40,000 mundos y las crisis de A1 las elegí yo. Muestran que la decisión es sensible, no cuál es la crisis correcta.
