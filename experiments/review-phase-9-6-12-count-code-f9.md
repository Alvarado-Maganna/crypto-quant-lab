# Revisión del código del conteo de 6-12, la nota corregida y la enmienda 6 (Fase 9)

Commit revisado: `cff45d2ea4fb92742860a2715dd3a32bf921d9da`, contra `b1d2f4e15d83fd7251dd0f47ead329702335f3eb`, rama `feat/phase-9-6-12`.

No edité el repositorio, no lancé la descarga, no abrí precios, ganancias ni tasas, no corrí el conteo y no busqué resultados publicados.

**Lo que corrí:**

- `tests/test_value_signal.py`, `tests/test_doors.py`, `tests/test_basket_grade.py` y `tests/test_seal_check.py`: 246 pruebas pasan.
- `scripts/check_seals.py`: 149 entradas, 0 problemas.
- `scripts/download_phase9_612.py` sin `--launch`: solo muestra el plan.
- 45 errores plantados y otras pruebas con datos inventados, en copias fuera del repositorio.

No corrí `tests/test_rehearsal*.py` ni la suite completa.

## Veredicto: pedir cambios

**0 STOP, 0 altos, 1 medio, 9 bajos.**

- La señal, la descarga y el conteo hacen lo que dice la nota. No encontré ningún error que cambie el número del conteo.
- El medio está en otra parte: el percentil de la tarjeta. No toca la descarga ni el conteo. Afecta la etiqueta de una tarjeta futura.

## Problema que bloquea

### Medio

**M1. Con el percentil de la tarjeta, el código cambia la etiqueta y el veredicto del protocolo, y los textos sellados piden dejarlos igual.** `src/basket_grade.py` (`label_and_verdict`, línea 158, y `grade_basket`, línea 388) y `src/doors.py` (`open_door`, línea 43).

- **Qué dicen los textos sellados.**
  - Enmienda 5, E3: la tarjeta muestra "the verdict and the labels of the protocol, unchanged, and next to them whether this percentile was met".
  - `experiments/phase-9-fallen-design.md`, F6, punto 6: lo mismo, con tres textos posibles: "met", "not met" o "no percentile was enough".
- **Qué hace el código.** Pone el 99 en lugar del 90 dentro de la propia etiqueta. Ejemplo inventado, con percentil 95.88 y lo demás cumplido:

| Llamada | Etiqueta | Veredicto |
|---|---|---|
| Sin percentil (protocolo) | indications | confirmed |
| Con `percentile=99` | nothing | refuted |

- **Por qué importa.** El texto de la etiqueta no dice que se usó 99. Quien la lea creerá que el protocolo la refutó. Con la puerta abierta pasa lo mismo: sale "not fit for practice" sin decir que con 95 sí pasaba.
- **Caso de 6-12.** Para "indications" ningún percentil alcanzó. El código no tiene cómo decir "no percentile was enough".
- **Qué cambia:** una decisión (la etiqueta y el veredicto de la tarjeta). No cambia ningún número medido ni el conteo. Hoy ninguna tarjeta usa el parámetro.
- **Arreglo mínimo:** dejar la etiqueta, el veredicto y la puerta siempre con el percentil del protocolo, y devolver aparte si se cumplió el de la tarjeta, con esos tres textos. Hay que cambiar también las pruebas que hoy esperan "nothing" con 98.9.
- **Otra salida:** calcular las dos versiones y mostrarlas juntas. Las funciones ya lo permiten, pero hay que escribirlo en sus docstrings y probarlo.

## Sugerencias que no bloquean (bajos)

- **B1. Un valor mal escrito posterior a octubre de 2025 puede salir en un mensaje de error.** `read_board` convierte todas las tasas antes del corte. Con una tasa inventada `4.44x` de 2026, el error muestra `4.44x`. Solo pasa con un texto que no es número, y solo con tasas. Arreglo: saltar en `read_board` las fechas posteriores antes de convertir.
- **B2. Hay comprobaciones antes del corte.** Los días repetidos de las tasas y las fechas que no son un mes se revisan en el archivo entero. La nota dice que se corta "before anything is checked". No muestran valores, pero un defecto de 2026 detendría el paso. El arreglo de B1 cubre la parte de las tasas.
- **B3. Un estado desconocido en H.15 se salta en silencio.** Solo se leen las observaciones con `OBS_STATUS="A"`. Si el archivo usa otra letra para una tasa válida, ese día se pierde sin aviso y se toma uno anterior. No tengo indicios de que ocurra. Arreglo: aceptar una lista corta de estados "sin dato" y detenerse con cualquier otro.
- **B4. Repetir la descarga no deja huella en Git antes del conteo.** Si alguien borra `data/phase9_612`, puede bajar otra vez y nada lo nota. Si S5 falla, la carpeta queda, así que repetir obliga a borrarla. Arreglo: copiar los sha256 de `download.json` al reporte antes de borrar nada.
- **B5. La prueba "shows only the count" no vigila todo lo que promete.** Planté un campo `changes` en `count.json`, fuera de `count`, y una línea extra en pantalla con un mes. Las dos cosas pasaron las pruebas. El código de hoy está bien. Arreglo: comparar todas las claves del archivo y la salida exacta.
- **B6. Tres límites de S5 no están bien probados.** Sobreviven tres cambios:
  - subir de 5 a 10 % los trimestres que pueden fallar;
  - cambiar los 14 días por 8 o por 40;
  - quitar el mínimo de -1 % de las tasas.
- **B7. Falta una nota en `experiments/holdout-log.md`.** La primera revisión la sugería (A1). La excepción está en la enmienda 6, pero quien lea solo el registro no la verá.
- **B8. El segundo conteo no se puede hacer con este programa.** F1 pide repetirlo después del sello con los mismos archivos. El programa se niega si la carpeta de salida existe y no compara los sha256 con los del primero. Hay que resolverlo antes de la tarjeta, no ahora.
- **B9. El precio de octubre de 2025 podría no ser un promedio terminado** si el archivo se actualizó por última vez ese mes. La nota ya dice que S5 no comprueba el promedio. Se podría guardar solo un sí o no: "el archivo trae meses posteriores". Afecta como mucho a un mes.

## Respuestas a las siete preguntas

### 1. ¿Están resueltos A1, M1, M2 y M3?

Sí, los cuatro.

| Punto | Cómo quedó |
|---|---|
| A1 | Enmienda 6, F3, y nota, S5: el archivo viene entero y se corta en memoria |
| M1 | S5: solo repetir una descarga o corregir una lectura; si no basta, 6-12 no corre |
| M2 | S5, punto 2: 0.5 % del valor de la recta |
| M3 | S3: hasta diciembre de 2005, el último día con tasa; desde enero de 2006, el último día de bolsa |

Las tres decisiones del dueño están escritas como las tomó: la excepción de Shiller, el 0.5 % y ninguna otra fuente de tasas.

No vi contradicciones nuevas en los textos. F3 se aparta de PF1, pero lo dice y es la excepción aceptada. La contradicción que encontré está en el código (M1 de esta revisión).

### 2. ¿El código hace lo que dice la nota?

Sí, punto por punto.

| Punto | Resultado |
|---|---|
| Trimestres | Correcto en los doce meses; enero de 1962 usa septiembre de 1961 |
| Cinco tasas y último día | Correcto; el último día queda fuera, y un calendario más largo no cambia nada |
| Diferencia | Correcta: 100 x ganancias / precio, menos la tasa, sin redondear |
| Umbral | Correcto: desde enero de 1962 hasta el mes m, incluido |
| Desigualdad estricta | Correcta; si es igual, efectivo |
| 394 meses | Correcto: de febrero de 1993 a noviembre de 2025 |
| Primera entrada | Cuenta como cambio, igual que en PF8 |
| S5 | Correcto; 0.49 % pasa y 0.51 % falla |

Probé el umbral con todos los tamaños de 373 a 766 meses, 30 veces cada uno, con números inventados: 0 diferencias por redondeo.

### 3. ¿Puede salir algo posterior a octubre de 2025? ¿Puede quedar a medias?

- **Disco y conteo:** no. Solo se guardan las tablas cortadas. Del original quedan la dirección, la hora, el tamaño y el sha256.
- **Pantalla y errores:** no en el uso normal. La única salida que encontré es B1.
- **A medias:** no. Escribe en una carpeta `.partial` y la renombra al final. Si se corta, `.partial` solo tiene datos ya cortados y el siguiente intento la borra.
- **Repetir:** se niega si la carpeta existe. Lo que no detecta es que alguien la borre (B4).

### 4. ¿El conteo muestra de más? ¿Conoce el futuro?

- **No muestra nada prohibido.** Añade el número de meses de la ventana (394), que sale del primero y el último. No guarda meses de cambio ni posiciones.
- **No conoce el futuro en ningún mes.** Cambiar datos posteriores a la decisión no altera nada anterior. Queda el límite ya declarado: las ganancias son las cifras de hoy, con sus correcciones.

### 5. ¿Es probable que lea bien los archivos reales?

Sí, por lo que recuerdo de esos formatos. No los abrí.

- **`ie_data.xls`:** busca la fila `Date, P, D, E` en la hoja "Data". Si no está exactamente una vez, se detiene. Octubre escrito `.1` se lee bien; lo probé en todos los meses de 1871 a 2026.
- **H.15:** busca la serie por su nombre y se detiene si no está exactamente una vez. Los días sin tasa se saltan bien.
- **Enlace de la página:** si hay varios enlaces distintos o ninguno, se detiene, y queda `--index-file`.
- **Donde sigue en vez de parar:** B3.

### 6. ¿El percentil solo puede endurecer? ¿Lo anterior queda igual?

- **Solo endurece.** Rechaza valores menores que los del protocolo, mayores que 99 y los que no son enteros. En 20,000 casos inventados, ninguno mejoró con 99.
- **Lo anterior queda igual.** Con el valor por defecto, el código viejo y el nuevo dieron resultados idénticos en esos 20,000 casos (etiqueta, equipo y puerta).
- **El problema es dónde se aplica:** M1.

### 7. ¿Las pruebas detectan errores plantados?

En casi todo. De 45 errores, detectaron 37. Los 8 que pasaron:

- 2 no cambian ningún resultado: el percentil sin interpolar, que no altera ninguna decisión, y copiar la carpeta en vez de renombrarla;
- 4 son los límites de S5 (B6);
- 2 son lo que muestra el conteo (B5).

Detectaron todos los que planté en trimestres, elección del último día, diferencia, desigualdad, mes de la posición, primera entrada, corte de octubre de 2025, sha256 y repetición. En el umbral solo pasó el que no cambia nada.

## Lo que está bien

- La señal se comprueba con un segundo cálculo, lento e independiente.
- El corte se hace en memoria y el conteo verifica el sha256 de cada tabla antes de usarla.
- Los mensajes de S5 dicen cuántos meses fallan y cuál es el primero, nunca un valor.
- El conteo guarda el archivo antes de mostrar el número, así que no se puede ver sin dejar registro.
- `xlrd` tiene versión fija y su razón escrita. No hay claves, datos ni rutas con nombre de usuario en los archivos nuevos, y todo está en inglés.
- Costos y comparación con referencias no aplican aquí: este código no calcula ninguna ganancia.

## Qué falta para aprobar

Resolver M1. Los bajos son opcionales. Si se toca alguno antes de bajar los datos, que sean B1 y B3, porque los dos están en la lectura del archivo real.
