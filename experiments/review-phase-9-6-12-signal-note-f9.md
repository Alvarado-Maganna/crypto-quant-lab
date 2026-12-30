# Revisión de la nota de la señal de 6-12 y de la enmienda 6 (Fase 9)

Commit revisado: `6da71ae2887f1e18ae0ae6456754e56ca1bdd133`, rama `feat/phase-9-6-12`.
Archivos: `experiments/phase-9-6-12-signal-note.md` y `experiments/phase-9-amendment-6.md`.

No edité nada, no bajé datos, no abrí precios, ganancias ni tasas, no calculé la señal y no busqué resultados publicados. Corrí `scripts/check_seals.py`: 149 entradas, 0 problemas. No corrí la suite de pruebas.

## Veredicto: pedir cambios

**0 STOP, 1 alto, 3 medios, 12 bajos.**

- La regla está bien pensada y el uso de los trimestres es correcto mes por mes.
- El alto: el archivo de Shiller viene entero, así que probablemente trae precios del índice posteriores al 2025-11-30. El protocolo prohíbe bajarlos y ningún texto lo menciona.
- Los tres medios son huecos de texto que se cierran con una o dos frases cada uno.

## Problemas que bloquean

### Alto

**A1. Bajar `ie_data.xls` entero puede traer precios del bloque visto y del holdout.** Nota, S1, S2 y S5 punto 4.

- **Qué pasa.** Es un solo archivo, sin opción conocida de pedir fechas. No lo abrí. Por lo que es, se espera que llegue hasta su última actualización, y hoy es diciembre de 2026.
- **Contra qué choca:**
  - Protocolo, PF1: "no price after that day is downloaded" (el día es 2025-11-30).
  - `experiments/phase-9-sealed-list.md`: "No later price is downloaded".
  - `CLAUDE.md`: el holdout no se carga sin permiso del protocolo.
  - El promedio mensual del S&P 500 es, en la práctica, el precio de lo que SPY sigue.
- **Antecedente.** El código de la Fase 8 (`src/data/funds.py`) pide la fecha final en cada petición y rechaza filas posteriores.
- **Qué cambia:** una regla (qué se puede bajar y guardar). No cambia la señal, que termina en octubre de 2025.
- **Arreglo mínimo:**
  - Decir en la nota que el archivo viene entero. El programa lee solo fecha, precio y ganancias, y corta en octubre de 2025 antes de revisar, mostrar o guardar nada. En `data/` queda solo la parte cortada, con el sha256 del original.
  - Lo mismo para las tasas, si la página de la Reserva Federal no deja pedir fechas.
  - Como PF1 dice "downloaded", el corte no basta por sí solo. El dueño tiene que aceptar esa excepción por escrito, y conviene una nota fechada en `experiments/holdout-log.md`.

### Medios

**M1. Si una comprobación falla, la nota permite cambiar la regla después de abrir el índice.** Nota, última frase de S5, y S3 ("without a dated note").

- **Qué pasa.** S5 dice que qué hacer "is decided in a dated note". Para entonces, el archivo con el precio del índice ya se abrió.
- **Contra qué choca.** La lista sellada pide fijar todo antes de abrir precios del índice. También dice "Nothing of the note changes once it is committed" y "If no source allows the rule, 6-12 does not run". La propia nota repite que nada cambia.
- **Qué cambia:** una regla. Deja abierta la elección de otra fuente u otro retraso con el índice ya abierto.
- **Arreglo mínimo:** "Solo se puede repetir una descarga o corregir un error de lectura, sin cambiar fuente, retraso ni regla. Si eso no basta, 6-12 no corre". Si el dueño quiere permitir otra fuente de tasas, se nombra desde ahora.

**M2. La comprobación de la línea recta no tiene tolerancia.** Nota, S5 punto 2.

- **Qué pasa.** Las cifras de un archivo pueden venir redondeadas. No se dice cuánto se puede apartar un mes de la recta.
- **Consecuencia.** Con igualdad exacta podría fallar casi todo. Con una tolerancia amplia no fallaría nada. Dos personas podrían llegar a "se detiene" y "sigue" con el mismo archivo, y la tolerancia se elegiría viendo los datos.
- **Qué cambia:** una decisión (seguir o parar), no la señal.
- **Arreglo mínimo:** fijar un número. Por ejemplo: "cada uno de los dos meses intermedios está a menos de 0.5 % del valor de la recta; si no, ese trimestre falla". El 0.5 % es una propuesta mía, no una medida.

**M3. El "último día" de las tasas depende de un calendario que va a cambiar.** Nota, S3, "Before the first year of the exchange calendar that the lab has".

- **Qué pasa.** Hoy el calendario del laboratorio empieza en 2006 (`src/fund_audit.py`, `START`). Para auditar SPY desde 1993 habrá que extenderlo. Entre 1993 y 2005, una persona usaría el último día de bolsa y otra el último día con tasa.
- **Dónde podría notarse.** El viernes 2002-03-29 la bolsa cerró por Viernes Santo. Si ese día tiene tasa publicada, las dos lecturas toman cinco días distintos.
- **Qué cambia:** un número. El efecto sería muy pequeño, pero un mes al borde del umbral podría cambiar.
- **Arreglo mínimo:** escribir la fecha. Por ejemplo: "hasta diciembre de 2005, el último día con tasa publicada; desde enero de 2006, el último día de bolsa".

## Sugerencias que no bloquean (bajos)

**En la nota**

- **B1. "Every report filed on time is out" no es exacto.** Con 90 días, el plazo de un año que cierra en diciembre cae el 30 o 31 de marzo.
  - En 1996, 2001 y 2002 ese día fue fin de semana. Si el plazo pasa al siguiente día hábil, cae el 1 o 2 de abril, el mismo día de la compra. Desde el año fiscal 2003 las empresas grandes tienen plazos más cortos.
  - Un informe entregado a tiempo podía salir después de decidir. Basta con "almost every". El retraso no tiene que cambiar.
- **B2. "The choice closest to the sheet" necesita su razón.** Con 45 días, tres de los cuatro trimestres ya serían públicos con dos meses de retraso. La razón para usar tres siempre es buena: hay empresas cuyo año termina en otros trimestres y tienen 90 días. Falta escribirla.
- **B3. Nombrar las columnas.** Según recuerdo, el archivo trae precio y ganancias nominales y también ajustados por inflación. La descripción apunta a las nominales, pero conviene decir "nominal". También conviene avisar que octubre puede venir escrito como `.1` y confundirse con enero.
- **B4. S5 no comprueba que el precio sea el promedio del mes,** ni que las cifras finales sean definitivas y no estimadas. Al menos debe decirlo como límite.
- **B5. "Once it is committed" ya se cumple al pie de la letra,** porque la propuesta está en un commit. Conviene "once it is reviewed, approved and committed", y meter la nota en la lista de sellos.
- **B6. FRED.** La Fase 8 sí guardó DGS3MO bajada de FRED. La nota da a entender que el laboratorio no lo hace. Conviene decir de dónde saldrá la tasa del efectivo de PF3.

**En la enmienda**

- **B7. El punto 4 de F1 dice que 6-12 no abre precios de su mercado.** Es cierto para SPY, pero el promedio mensual del índice es casi lo mismo. Conviene declararlo.
- **B8. No queda claro qué auditoría va antes del conteo:** solo la de los datos de la señal, o también la de SPY. La lista permite que la auditoría cambie el primer mes, y F1 dice que después del conteo la ventana no cambia. Conviene que toda la auditoría termine antes.
- **B9. "The first and the last month" es ambiguo.** Puede ser el de la ventana o el del primer y último cambio. Lo segundo diría cuándo cambia, y el mismo punto lo prohíbe. Escribir "of the window".
- **B10. Los dos conteos deben usar los mismos archivos, con el mismo sha256.** Además, si el conteo no llega a 30, no se repite con otra versión del archivo. Un error de código se corrige con revisión y mostrando los dos números.
- **B11. El conteo de 2-7 debe esperar su turno.** F2 dice "one card at a time", pero no "un conteo a la vez". Conviene decir que se hace cuando el resultado de 6-12 ya está escrito.
- **B12. Si hay menos de 30, no habrá tarjeta,** pero PF9 pone en la tarjeta la etiqueta "not evaluable". Falta decir en qué archivo queda el resultado (regla 6 del laboratorio).

## Respuestas a las siete preguntas

**1. ¿Cierra todo lo abierto? ¿Dos personas tendrían señales distintas?**

| Punto abierto en la lista | ¿Cerrado? |
|---|---|
| Fuente de ganancias y precio | Sí, falta "nominal" (B3) |
| Tipo de ganancias | Sí: se usa la columna y se declara que no se sabe el tipo |
| "One month old" | Sí, sin ambigüedad |
| Fuente, términos y base de las letras | Sí |
| "The last week" | Casi: M3 |
| Cuándo se publica cada tasa | Sí |

Dos personas podrían diferir en pocos meses por M3, y en seguir o parar por M2. En lo demás obtendrían lo mismo. La cuenta de 394 decisiones es correcta. Probé la función del percentil con números inventados, para los tamaños que tendrá la serie, y no encontré problemas de redondeo en los empates.

**2. ¿Usa algo que no era público?**

| Trimestre que termina en | Se usa en las decisiones de fin de | Meses desde el cierre |
|---|---|---|
| Diciembre | marzo, abril, mayo | 3, 4, 5 |
| Marzo | junio, julio, agosto | 3, 4, 5 |
| Junio | septiembre, octubre, noviembre | 3, 4, 5 |
| Septiembre | diciembre, enero, febrero | 3, 4, 5 |

- **Ganancias:** la tabla coincide con el texto y no hay huecos. Enero de 1962 usa septiembre de 1961, y S5 empieza justo ahí. El retraso está bien argumentado, salvo B1 y B2.
- **Correcciones posteriores:** el archivo trae las cifras de hoy. Eso sí es información del futuro, no tiene arreglo gratis y está declarado.
- **Precio:** el promedio del mes se conoce con el último cierre. Correcto.
- **Tasas:** la del día anterior al último sale a las 16:15 del último día, antes de la siguiente apertura. Correcto con el horario de hoy. No comprobé que en los años 90 fuera igual.
- **Umbral:** solo usa meses hasta m. Los años anteriores a 1970 no crean decisiones.

**3. ¿Es lo más cercano a la hoja? ¿Se declaran los cambios?**

En general sí. Están declarados el retraso, los cinco días sin contar el último y la base de descuento. La lista ya declaraba el mes m dentro de su percentil, la interpolación y el efectivo. Queda B2.

**4. ¿Bastan las comprobaciones de S5?**

Cubren lo principal: huecos, signos, rango y trimestres. Las consecuencias están escritas antes, pero falta la tolerancia (M2) y lo que sigue a "stops" queda abierto (M1). Falta también el corte de fechas (A1).

**5. ¿Contradice algo la enmienda 6? ¿Un conteo antes de la tarjeta deja elegir?**

- Cambia el orden de B1 (enmienda 2), y lo dice. No choca con PF8, con el percentil 99 de la enmienda 5 ni con la lectura del estudio de la enmienda 4 (G3). Tampoco con `CLAUDE.md`, que pide un sí para cada conteo. Los roces menores son B8 y B12.
- El conteo deja poco que elegir: la regla está sellada, el código se revisa antes y el número no dice nada de ganancias. El riesgo que queda es repetirlo hasta llegar a 30, y lo cierra B10.

**6. ¿Es correcto el punto 4 de F1 para 2-7?**

Sí. 2-7 ordena los mercados por su propio rendimiento, así que su conteo necesita precios. Mostrar solo el número de meses es la protección adecuada. Falta decir que espera su turno (B11). Si a 2-7 le queda algo abierto, el punto 1 ya pide una nota revisada antes.

**7. ¿Es exacto lo que dice de sus fuentes?**

- **Coincide con `experiments/phase-9-m4-data-inventory.md`, sección 2.9:** la línea recta desde 1926, el precio promedio de cierres diarios, DTB3 a descuento desde 1954, la falta de fechas de publicación y los términos de FRED.
- **No comprobado, porque no abrí páginas:** el horario de H.15, los números de las publicaciones de la SEC y que la Reserva Federal ofrezca la serie desde 1962. Los plazos de 90 y 45 días y su reducción desde 2003 coinciden con lo que sé.
- **Inexacto:** "every report filed on time is out" (B1).

## Lo que es decisión del dueño

- **Contar antes de la tarjeta.** Ahorra trabajo si 6-12 no llega a 30. A cambio, quien escriba la tarjeta ya sabrá el número de cambios. La enmienda lo dice.
- **Menos de 30 meses.** 6-12 termina como "not evaluable", su estudio no se lee y sigue 2-7. Con unos 31 esperados (estimado), es una posibilidad real.

## Lo que está bien

- La nota declara sus límites sin esconderlos, sobre todo las correcciones posteriores.
- En la duda elige lo que sabe menos, como pide la lista.
- Excluye la tasa del último día por una razón clara de publicación.
- La enmienda limita bien lo que el conteo puede mostrar y repite el conteo después del sello.
- No hay datos, claves ni rutas con nombre de usuario en el commit, y los textos del repositorio están en inglés.

## Qué falta para aprobar

Resolver A1, con la aceptación escrita del dueño, y M1, M2 y M3. Los bajos son opcionales. Si se toca alguno, que sean primero B1, B9 y B10.
