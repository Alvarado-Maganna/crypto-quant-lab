# Revisión corta del commit ada70664b3d0d3ce29561866c57d3542b6e1fcda (feat/phase-9-2-7, solo lo que cambió desde 985a77c098239578c32e2799b6def0fce921da59)

**Resultado: 0 STOP, 0 altos, 0 medios, 5 bajos. Veredicto: aprobar.**

No abrí `data/`, no corrí el conteo real, no busqué resultados publicados y no edité el repositorio. Todo lo probé con datos inventados.

## 1. ¿Es correcto el razonamiento de H2?

**Sí.**

- **Dónde entra marzo de 1996.** La señal divide el valor de un mes por el de 54 meses antes. Marzo de 1996 solo es la base de septiembre de 2000, o sea, de la parte comprada para octubre de 2000. Esa parte vive hasta septiembre de 2003.
- **Por qué solo cambia un mes.** Septiembre de 2003 cuenta siempre, porque antes hay efectivo y las otras 35 partes ya tienen mercados. Octubre de 2003 es el único mes que se compara con uno donde vive la primera parte.
- **Comprobación propia (medido).** Escribí la regla original aparte, con marzo de 1996, y la comparé con el código en 150 mundos inventados, con 4 primeras partes en cada uno. En los 600 casos el conteo verdadero fue uno de los dos números: 166 veces el menor y 434 el mayor. Entre las 4 variantes de cada mundo, solo cambió octubre de 2003.

## 2. ¿Hace el código lo que dice H3?

**Sí** (medido):

- **Orden de los resultados:** probé todas las parejas de conteos de 1 a 59, con tres niveles de diferencia entre fuentes. Hubo 0 desacuerdos con la tabla.
- **Meses sin cierre:** si faltan en varios fondos, meses y fuentes, el mensaje los dice todos (ver B3). Si solo falta marzo de 1996, el conteo sigue.
- **Cierres:** van de abril de 1996 a octubre de 2025 (355 meses) en las dos fuentes. Quitar los días de marzo no cambia los valores de los demás meses.
- **Carpeta:** escribe en `experiments/phase-9-2-7-count-2`, que todavía no existe, y se niega si ya existe. La primera no cambió.

## 3. ¿Es honesta la enmienda? ¿Contradice algo?

**Es honesta en lo principal.** Dice que la regla cambió después de abrir los datos, que por W4 y G1 tocaba la auditoría completa, y qué se vio. Coincide con `experiments/phase-9-2-7-count/count.json`: el conteo está vacío y solo hay filas, fechas y nombres de fondos. Que nadie vio nada más es palabra del dueño y del autor; Git no puede probarlo.

**No encontré contradicción** con el protocolo (PF8), la lista sellada ni `CLAUDE.md`. No hay un resultado visto que cambie una regla, y la ventana y el límite de 30 siguen iguales. Cambia la nota y la enmienda 7, y lo declara. Usa los mismos archivos, como pide F1 de la enmienda 6.

## 4. ¿Se rompió algo?

No encontré nada. La señal, los empates, los límites, la comparación entre fuentes y lo que se muestra siguen igual, salvo que cada conteo son ahora dos números.

## Hallazgos (todos bajos)

- **B1. "Es un número o el siguiente" a veces es más ancho de lo necesario.** Si las otras 35 partes ya tuvieran los 16 mercados en septiembre de 2003, el número menor sería el exacto. El código daría igual los dos. Solo puede mandar a la auditoría sin necesidad; nunca da una decisión falsa. No pasó en mis 150 mundos.
- **B2. H2 dice que el cierre "is used only by the first part", y falta un uso.** También servía para comparar el rendimiento de abril de 1996 entre fuentes (W4). Ahora se comparan 5,664 rendimientos y no 5,680. H3 lo deja ver, pero no lo dice.
- **B3. "All the months without a close" tiene una excepción.** Si un fondo tiene además un dividendo no válido, el programa dice ese problema y no sus meses. Igual se detiene.
- **B4. H3, punto 5, solo habla de "If 2-7 goes on".** Si el resultado es "primero la auditoría", sus reglas también deben decir qué se hace con marzo de 1996, y qué pasa si los dos números siguen a ambos lados de 30.
- **B5. La enmienda no cita que la nota decía "Nothing of this note changes once it is reviewed, approved and committed".** Sí admite que cambia la nota y una regla con los datos ya abiertos. Citar la frase lo haría más claro.

## Pruebas

- `tests/test_weak_signal.py`: pasan las 29. Una de ellas prueba las 4,368 primeras partes posibles en un mundo inventado.
- Sellos: 153 entradas, 0 problemas. No hay claves ni datos en el cambio.
- No corrí la suite completa ni planté errores en el código nuevo.

## Veredicto

**Aprobar.** Ningún hallazgo cambia un número, una regla o una decisión del conteo. Esto no es permiso para contar: ese sí lo da el dueño.
