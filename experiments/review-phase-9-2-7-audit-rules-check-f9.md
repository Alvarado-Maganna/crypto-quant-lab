# Revisión corta: arreglos de la auditoría de 2-7

Commit `4fea7544a5cdbb94bc52baf7c633c5277af5363e`, contra `045a6534e164e50dded79b79c6288b6f59cf1270`.

**Veredicto: aprobar. 0 STOP, 0 altos, 0 medios, 5 bajos.**

**Qué corrí,** con datos inventados: `tests/test_pair_audit.py`, `test_value_signal.py`, `test_weak_signal.py` y `test_seal_check.py` (157 pasan); sellos (153 entradas, 0 problemas); y 20 errores plantados en una copia fuera del repositorio: 19 atrapados, 1 escapó (N3). No abrí `data/`, no lancé la descarga ni la auditoría y no busqué resultados.

## ¿Están resueltos M1, M2 y M3?

- **M1: sí.** Repetí los casos: el split olvidado en las dos fuentes en 2000, el cierre tomado de Yahoo con 20 % de error y el error de 30 % en marzo de 1996 ya salen, y la auditoría no pasa. D8 dice que una caída falsa de 20 % en las dos pasaría. Queda un hueco pequeño (N1).
- **M2: sí.** D6.4 y D5 dicen lo que decidió el dueño: no pasa y es definitivo; si un pago está mal en las dos, se retira la etiqueta o la puerta, no hay paper y no se califica otra vez. El costo está en D6.4 (perder una buena idea). D5 no dice el suyo junto a la regla (N4).
- **M3: sí.** D7 declara que amplía F3 de la enmienda 6 y dice el costo.

## ¿Y B1 a B9?

| | Estado |
|---|---|
| B1, B2, B3, B4 | Resueltos en texto o código. B1, B2 y B4 tienen prueba nueva; B3 ya la tenía |
| B5 | Resuelto, salvo un mensaje de parada (N3) |
| B6 | Resuelto en el texto; el programa todavía no lo hace (N2) |
| B7 | Resuelto en el texto: la ficha exige que la auditoría haya pasado |
| B8 | Las filas copiadas y los cierres fuera de rango se cuentan, no detienen. D5 dice que son informativos |
| B9 | Resuelto: mensaje corregido y segundo corte de fecha |

## Hallazgos, todos bajos

- **N1. Un error de Yahoo dentro de abril de 1996 todavía puede pasar a las dos fuentes.** `src/pair_audit.py`, línea 115, solo mira el rendimiento de la primera sesión de abril, pero D3 toma el del mes entero. Con un salto falso de 30 % a mitad de abril en Yahoo, la auditoría pasó, aunque Tiingo tiene esos días y podía desmentirlo. D8 da a entender que algo así, de más de 5 puntos, se vería. El efecto es muy pequeño: solo toca la primera de 36 partes, que en la ventana solo vive en septiembre de 2003. Arreglo: comparar en las dos fuentes el tramo del primer al último cierre de abril, o decirlo en D8.
- **N2. D8 promete una segunda auditoría que el programa no sabe hacer.** No lee un archivo de correcciones, no puede dar por resuelta una diferencia confirmada como real y no acepta otra carpeta. "Nothing else changed" no se puede cumplir al pie de la letra, porque habrá que cambiar el programa. No afecta la primera corrida. Arreglo: añadir "y el cambio del programa para leerlo, revisado antes".
- **N3. Falta una prueba.** Puse un precio en el mensaje "cannot be taken from the other source" y ninguna prueba lo notó. Hoy ese mensaje solo lleva fuente, fondo y fecha.
- **N4. D5 no dice cuánto es un pago "mal".** Ahora eso quita la etiqueta, y se decidiría después de ver el resultado. Los informes pueden redondear. Arreglo: fijar la tolerancia, y decir el costo, a más tardar en la ficha antes de sellarla.
- **N5. Dos frases no encajan del todo.** D1 dice que antes del 2003-08-29 solo se usan los fines de mes, pero D5 ahora mira todos los días. Y D2 cambia W2 dentro de la ventana, aunque F1 de la enmienda 6 dice que la nota no cambia después del conteo. Solo importaría si falta el cierre del último día de un mes. Arreglo: una frase en cada punto.

## ¿Contradicciones, algo roto o mensajes con datos?

- Fuera de N1, N2 y N5, no encontré otra contradicción con el protocolo, la lista sellada, las enmiendas 5 a 8 ni `CLAUDE.md`.
- No encontré nada roto de lo que la primera revisión dio por bueno. En `src/value_signal.py` solo cambió un mensaje.
- Ningún mensaje nuevo lleva un precio, un rendimiento exacto ni una tasa. El aviso "moves over 5 points" dice que un fondo se movió más de 5 puntos en una fecha, sin tamaño ni signo, igual que la lista de movimientos grandes.

## Veredicto

**Aprobar.** Ningún bajo impide correr la primera auditoría. N2 y N4 conviene cerrarlos antes de que hagan falta: N2 antes de una segunda auditoría y N4 antes de sellar la ficha.
