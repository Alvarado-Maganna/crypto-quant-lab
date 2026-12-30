# Revisión: auditoría de 2-7 con dos fuentes

Commit `fae60fbd52b8113ee1b8d7a5bff47bfd3936e930`, contra `d364ee7a225eb9c38f94f110776e05b5e1ede083`.

**Veredicto: pedir cambios. 0 STOP, 0 altos, 3 medios, 9 bajos.**

La parte central del código hace bien sus cuentas. Los tres medios son:
- un error que las dos fuentes comparten puede pasar aunque sea grande, y las reglas dicen otra cosa;
- las reglas dejan calificar la ficha otra vez;
- la descarga de la tasa contradice la enmienda 6 y no dice su costo.

No abrí `data/`, no lancé la descarga ni la auditoría, no edité el repositorio y no busqué resultados ni el estudio.

**Qué corrí** (todo con datos inventados):
- `tests/test_pair_audit.py`, `tests/test_value_signal.py` y `tests/test_weak_signal.py`: 78 pasan.
- `scripts/download_phase9_rate.py` sin `--launch`: solo muestra el plan.
- `scripts/check_seals.py`: 153 entradas, 0 problemas.
- 29 errores plantados en una copia fuera del repositorio.

## Problemas que bloquean

### M1 (medio). Un error compartido de más de 5 puntos puede pasar sin aviso, y D8 dice lo contrario
`experiments/phase-9-2-7-audit-rules.md` (D5 y D8, "What it could cost"); `src/pair_audit.py`, línea 169.

D8 dice que "an error under 5 points that both sources share is not seen". Se entiende que uno mayor sí se ve, y no es así. El límite de 5 puntos compara una fuente con la otra: si las dos tienen el mismo error, la diferencia es 0. Solo queda la lista de movimientos de más de 25 %, y esa lista solo mira desde el 2003-08-29.

Medido con un fondo inventado. En los cuatro casos la auditoría **pasa**, sin diferencia gruesa ni movimiento grande:

| Error plantado | Qué sale |
|---|---|
| Split de 2 por 1 olvidado en las dos fuentes, en junio de 2000 | Nada |
| Caída falsa de 20 % o de 24 % en las dos, en 2011 | Nada |
| Falta un cierre en Tiingo y ese día Yahoo tiene un error de 20 % | Solo "taken from the other source", sin tamaño |
| Un error de 30 % en el cierre de marzo de 1996 de Yahoo | Solo "close of March 1996" |

- El primer caso es el más serio. Los precios de 1996 a 2003 entran en los rendimientos de 54 meses, así que ese error cambiaría el orden de los fondos durante años. D5 dice "a day" y no avisa que antes de 2003 no se mira.
- **Qué cambia:** puede cambiar un número (la señal, y con ella la ficha), y cambia una regla y el costo que el dueño aprueba.
- **Arreglo más pequeño:**
  1. Buscar los movimientos de más de 25 % en todos los días comunes desde el primer cierre de cada fondo, con una prueba.
  2. Corregir D8: "un error que las dos comparten solo se ve si mueve un día más de 25 %. Lo que una fuente toma de la otra ya no tiene testigo".

### M2 (medio). D6.4 y D5 permiten calificar otra vez una ficha terminada
`experiments/phase-9-2-7-audit-rules.md`, D6 punto 4 y último párrafo de D5.

- `CLAUDE.md` dice: "no finished card is re-graded". La decisión del dueño dice una sola corrida y un solo intento, y D6.1 y D6.3 lo repiten. Pero D6.4 dice "It can be graded again".
- Esa segunda oportunidad va en un solo sentido: solo existe cuando la ficha pasa con una fuente y falla con la otra, es decir, cuando casi pasó. Eso sube la probabilidad de dejar pasar una regla sin ventaja. El 10.35 % de la enmienda 5 no la incluye, y el texto no dice ese costo ni si suma al contador.
- La recalificación de D5 (un pago mal en las dos fuentes) solo ocurre si la ficha pasó, así que es más prudente. Pero choca con la misma frase de `CLAUDE.md`.
- El protocolo (5.1) dice que repetir solo para corregir un error de código no es otro intento. No habla de datos corregidos después de ver el resultado.
- **Qué cambia:** una regla y una decisión.
- **Arreglo más pequeño:** quitar de D6.4 desde "It can be graded again" y dejar "no pasa, y es definitivo". En D5, decir que la etiqueta se retira, o que el dueño acepta esa única excepción a `CLAUDE.md`. Si quiere conservar D6.4, tiene que escribirla como excepción, con su costo y su efecto en el contador.

### M3 (medio). La descarga de H.15 contradice la enmienda 6, y su costo no está escrito
`experiments/phase-9-2-7-audit-rules.md`, D7; `experiments/phase-9-amendment-6.md`, F3.

- El ZIP de la Reserva Federal trae todas las fechas, también las posteriores a noviembre de 2025. F3 aceptó algo así, tasas incluidas, "only for the signal of 6-12", y dice que PF1 sigue igual para todo lo demás. D7 hace lo mismo para 2-7 y no declara que amplía esa excepción.
- La decisión de usar H.15 es del dueño y no la califico. Lo que falta es su costo: por un momento la computadora tiene tasas posteriores al corte, y lo único que protege es el programa. FRED sí permitía pedir fechas.
- **Qué cambia:** una regla (amplía una excepción). Ningún número: el corte funciona.
- **Arreglo más pequeño:** una frase en D7 que extienda F3 a esta tasa y diga ese costo.

## Respuestas a las preguntas

**1. ¿Las reglas contradicen algo?**
- Sí, en M2 y M3. No encontré otra contradicción con PF2 a PF5, PF8, PF9, PF13, la sección 14, la lista sellada ni las enmiendas 5, 7 y 8.
- H.15 es la fuente que nombra PF3. D3 cierra lo que pedía H3.5 de la enmienda 8. D6.5 respeta los 30 meses.

| Decisión del dueño | ¿Escrita exactamente? | ¿Dice su costo? |
|---|---|---|
| Dos calificaciones, manda la más estricta | Sí en D6.1 a D6.3; D6.4 la contradice (M2) | Incompleto (M1 y M2) |
| Documentos solo si la ficha pasa algo; diferencias gruesas antes | Sí | Sí, pero con la frase equivocada de M1 |
| Tasa de H.15 y no de FRED | Sí | No (M3) |

**2. ¿El código hace lo que dicen las reglas?** Sí, salvo M1 y los bajos B1 a B4.
- Comprobé que están bien las 5,599 sesiones y las 267 aperturas.
- También los dividendos de un día sin fila, los de un día cerrado (pasan a la sesión siguiente), las unidades de cada fuente, marzo de 1996 y los límites de 5 y 13.

**3. ¿Puede un error de una sola fuente llegar a la ficha sin contarse?** Sí, estos:
- **Menos de 0.5 puntos:** no se cuenta. D6 responde bien, porque cada fuente se califica por separado.
- **Entre 0.5 y 5 puntos:** se cuenta por fondo, pero no se dice el día. D6 responde.
- **Meses de la ventana con más de 5 puntos sin un día grueso:** se cuentan, no se detienen (B1).
- **Un error que se copia a la otra fuente al rellenar:** sale la fecha, no que sea un error. **D6 no responde**, porque ya está en las dos.
- **Un error que las dos comparten:** D6 tampoco responde (M1).

**4. ¿Se muestra un precio, un rendimiento, un rango o una tasa?**
- No encontré ninguno en el reporte, el registro, la pantalla ni los mensajes de error.
- La lista de movimientos grandes dice que un fondo se movió más de 25 % un día, sin tamaño ni signo. Es lo que piden las reglas.
- Una tasa posterior a noviembre de 2025 no llega al disco: se descarta antes de convertirla en número. La prueba atrapa el error si se quita el corte.

**5. ¿Son bastante independientes las dos fuentes?**
- En lo diario, sí: como máximo 5 cierres de 5,599 y 13 aperturas de 267 por fondo y fuente, todos listados.
- En marzo de 1996, no: los 15 fondos de país usan el rendimiento de abril de 1996 de Yahoo en las dos calificaciones. El efecto es pequeño, porque solo toca la primera parte, que en la ventana solo vive en septiembre de 2003.
- Los errores que ya venían iguales en las dos no se pueden descartar así (M1).

**6. ¿La lectura de las letras de 6-12 sigue igual?** Sí. Comparé la función vieja y la nueva con 30 archivos inventados, buenos y malos: mismos valores y mismos mensajes.

**7. ¿Las pruebas atrapan errores plantados?** 18 de 29. Escaparon 11, y 2 de ellos no cambian nada en la práctica. Los demás están en B5.

## Bajos

- **B1.** Si falta el cierre del último día de un mes, la tabla diaria lo rellena (D2), pero la mensual usa un cierre de hasta tres sesiones antes (W2), en `src/pair_audit.py`, línea 148. En un caso inventado el mes difirió 11.9 puntos y la auditoría pasó; solo quedó contado. Es poco probable: por las filas de `count.json` no parece faltar ninguna sesión (derivado), y solo ocurriría con un cierre no válido. Conviene escribir cuál regla manda.
- **B2.** Las aperturas se comparan con logaritmos (líneas 165 y 166) y D4 habla de puntos. Una diferencia de 5.1 puntos no salió como gruesa; una de 5.2, sí.
- **B3.** Si falta el cierre del 2003-08-29, la auditoría se detiene, aunque D2 permite tomarlo de la otra fuente. Es prudente, pero no está escrito.
- **B4.** Unas filas repetidas se detienen con el mensaje equivocado: "a dividend is not possible" (línea 150).
- **B5.** Faltan pruebas para estos errores, que hoy el código no tiene:
  - no listar una apertura gruesa;
  - perder el dividendo de un día cerrado;
  - no ver un movimiento grande hacia arriba;
  - mostrar un precio en un aviso de parada o de diferencia gruesa;
  - intercambiar los archivos de Tiingo y Yahoo;
  - no aceptar un cierre tardío en marzo de 1996;
  - cambiar la tolerancia de los pagos o los años que se revisan.
- **B6.** D8 dice que la ficha usa "those files and no other", y el programa no corre dos veces. Si un documento corrige una diferencia gruesa, no está escrito cómo entra el valor corregido ni qué sha256 vale.
- **B7.** Los precios ajustados se guardan aunque queden diferencias gruesas por resolver. La ficha tendrá que exigir `passes: true`.
- **B8.** "Cierre válido" solo significa mayor que 0. No se buscan filas copiadas del día anterior ni cierres fuera de su mínimo y máximo, como hacía la Fase 8 (C4 y C5). Veinte días repetidos en las dos fuentes pasaron sin aviso.
- **B9.** `read_board` dice "the series of the bills" aunque lea otra serie. Y `rate_table` no tiene el segundo corte de fecha que sí tiene 6-12.

## Lo que está bien

- Ninguna señal, peso, cuenta ni calificación se calcula aquí, y ningún fondo se compara con otro. No vi uso de datos del futuro.
- Los cierres y las aperturas se rellenan con el rendimiento o la razón de la otra fuente, nunca con el precio del día anterior.
- La descarga es todo o nothing y una sola vez, y comprueba el commit y el sha256.
- Las fechas están en UTC. No hay claves ni datos en el commit.
- Los límites se fijaron antes de ver precios, y el texto dice que son juicios y no mediciones.

## Veredicto

**Pedir cambios.** M1 necesita un cambio pequeño de código, una prueba y corregir un texto. M2 y M3 son solo texto y decisión del dueño. Los bajos no bloquean, pero B5 y B6 conviene cerrarlos en la misma vuelta.
