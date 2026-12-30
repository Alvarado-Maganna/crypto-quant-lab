# Revisión del commit 0dfb1b59bdd13390def33a11d7921a96e5e501ff (feat/phase-9-2-7 contra origin/main)

**Resultado: 0 STOP, 0 altos, 1 medio, 7 bajos. Veredicto: pedir cambios** (un arreglo pequeño, antes de bajar).

No abrí precios, no lancé la descarga ni el conteo real, y no busqué el estudio. Todo lo probé con datos inventados, en una copia fuera del repositorio.

## Problema que bloquea

### M1 (medio). Una respuesta incompleta se guarda como si estuviera completa
`scripts/download_phase9_27.py`, `collect` (líneas 50-66) y `save` (69-81).

La Fase 8 tiene una regla para esto (`experiments/phase-8-m1-audit-rules-addendum-1.md`, B1): "There is one download, so an incomplete answer must not be saved as a complete one". Si una tabla trae menos del 95 % de las sesiones, o una fuente no trae ningún dividendo, es un fallo técnico: no se guarda nada y se puede repetir. La descarga de 2-7 también es única, pero no aplica esa regla, y ni la nota ni la enmienda dicen que se quitó.

Medido con datos inventados:
- **Tabla corta.** Tiingo dio solo las últimas 300 filas de EWJ. La descarga terminó bien y guardó la carpeta. Después el conteo se detuvo y dejó creada su carpeta de salida. Descarga y conteo quedan bloqueados por "una sola vez", y W1 ya no deja repetir la descarga, porque sí se guardó.
- **Sin dividendos.** Tiingo dio EWJ sin ningún dividendo. También se guardó sin aviso. En 6 mundos inventados aparte, con ese mismo error, el conteo de Tiingo cambió en 5 de ellos, hasta en 5 meses (por ejemplo 47 y no 42). Solo diferían 59 de 5,680 meses (1.04 %), lejos del límite de 5 %, así que W4 no lo ve.

**¿Cambia un número, una regla o una decisión?**
- Puede cambiar un **número**: uno de los dos conteos.
- Puede dejar el trabajo bloqueado y obligar a otra **decisión** del dueño.
- Si solo una fuente está mal, no puede dar por sí solo un "not evaluable" falso, porque ese resultado pide que las dos cuentas estén bajo 30.

**Arreglo más pequeño:** en `collect`, antes de guardar, usar las dos funciones que ya existen en `src/fund_audit.py`, y lanzar `FundsError` si alguna da un caso:
- `low_coverage(complete_days(tabla), ..., sessions=expected_sessions(...))`, con sesiones desde el inicio de los fondos (marzo de 1996) y no desde 2006;
- `no_payment(fund, dividendos)`, para cada fuente.

Además, una prueba por caso y una frase en W1 de la nota.

## Sugerencias que no bloquean (bajos)

- **B1. Los resultados de W4 se traslapan en el texto.** "The sources differ too much" y "Both under 30" pueden ser ciertos a la vez. La tabla no dice que gana la primera fila, y G1 dice "Both under 30: not evaluable" sin mencionar ese caso. El código sí lo fija (gana "differ too much") y una prueba lo cubre. Conviene agregar en W4 y G1: "The rows are read from top to bottom and the first that is met decides". Es barato ahora, y después la nota ya no cambia.
- **B2. Puede quedar una carpeta `data/phase9_27.partial`.** Si falla el disco al escribir, la carpeta final no aparece, pero la parcial se queda hasta el siguiente intento, que la borra. "A technical failure saves nothing" no es exacto en ese caso. `data/` no va a Git y el conteo nunca lee la parcial.
- **B3. Dos errores plantados no los detecta ninguna prueba nueva:** escribir directo en la carpeta final, sin `.partial`, y quitar la última revisión de fechas antes del disco. El segundo es una segunda barrera, porque las fechas ya se revisaron al leer. Falta una prueba que corte la escritura a la mitad.
- **B4. "What this check cannot see" está incompleta.** Tampoco ve un error grande en pocos meses de una sola fuente. Un split perdido en un fondo dio 1 mes distinto de 5,680, muy por debajo del 5 %. Lo que protege ahí es contar con las dos fuentes, y conviene decirlo.
- **B5. La ficha de Tiingo se pide con 2006-01-01,** no con 1996-03-01 como dice W1 (`fetch_tiingo_meta`). No cambia nada: solo se usan el símbolo y el nombre.
- **B6. Un conteo detenido también crea la carpeta de salida,** así que no se puede volver a correr sin borrarla o cambiar el código. Conviene decir en la nota qué se hace en ese caso.
- **B7. Aviso de pandas:** `float_precision` está en desuso (`scripts/download_phase9_27.py`, línea 93). Hoy funciona.

## Respuestas a las preguntas

**1. ¿Contradicen las reglas?** No encontré contradicción con el protocolo, la lista sellada, las enmiendas 1 a 6 ni `CLAUDE.md`. Con la Fase 8 hay una omisión no declarada: M1.
- **G1** está escrita como la decidió el dueño: revisión ligera con dos fuentes y auditoría completa solo si llega a 30. Dice qué parte de F1 cambia y qué puede costar.
- **G2** repite la protección de A2.6: el precio queda en memoria, no se guarda, no se muestra y no se usa. Dice qué pasa si se ve o se guarda uno. No tiene un párrafo de costo propio.
- El commit del slingshot que cita G3 existe y es del 2026-12-29.

**2. ¿El código hace lo que dicen la lista y la nota?** Sí.
- Rendimiento total con dividendos y splits en cada fuente. Los splits de Yahoo no se aplican dos veces.
- Fin de mes con tolerancia de tres sesiones.
- 54 meses: la primera decisión es de septiembre de 2000, con base en marzo de 1996.
- Cinco más bajos, 36 partes y empates por orden alfabético.
- Ventana de septiembre de 2003 a noviembre de 2025: 267 meses. El primer mes se compara contra efectivo, como pide PF8.

**3. ¿Puede salir un precio tardío, el precio actual de Yahoo o la clave?** No encontré un camino al disco, a la pantalla ni a un mensaje.
- Una fecha posterior a 2025-11-30 detiene todo antes de guardar.
- Planté una excepción de red que llevaba la clave y un precio en su texto. Solo se mostró el tipo de error y la línea.
- La carpeta final no puede quedar a medias. La parcial sí puede quedar (B2).

**4. ¿El conteo muestra algo que W5 no permite? ¿Conoce el futuro?** No a las dos.
- Muestra los dos conteos, el resultado, los meses de la ventana, las diferencias y los datos de los archivos. El JSON guarda además los nombres de los fondos, los sha256 y las versiones, que no dicen nada de la señal.
- Si se detiene, puede nombrar el fondo y el mes sin cierre. Es una revisión de datos y no de la señal.
- Las partes compradas con el cierre de un mes empiezan el mes siguiente. Los dividendos posteriores multiplican igual los dos extremos del rendimiento y se cancelan.

**5. ¿Los cuatro resultados están completos y sin traslape?** Completos, sí. Sin traslape, en el código sí; en el texto no del todo (B1). Los límites son correctos:
- 284 de 5,680 (5 % exacto) no es "demasiado"; 285 sí.
- 30 cuenta como 30 o más; 29 no.

**6. ¿La Fase 8 se comporta igual?** Sí. El valor por defecto sigue siendo 2006-01-01, y los programas de la Fase 8 no pasan el argumento nuevo. Pasaron las 376 pruebas de `tests/test_phase8_m1_download.py` y `tests/test_fund_audit.py`.

**7. ¿Las pruebas detectan errores plantados?** Casi todos. Planté 34 errores:
- 29 los detecta `tests/test_weak_signal.py`.
- 3 más los detectan las pruebas de la Fase 8: el inicio por defecto de Yahoo y las dos primeras revisiones de fechas tardías.
- 2 no los detecta `tests/test_weak_signal.py`, y ninguna otra prueba cubre este programa (B3).
- Además, ninguna prueba cubre M1.

## Lo que está bien

- `tests/test_weak_signal.py`: pasan las 19 pruebas. Una calcula la señal de otra forma, lenta e independiente.
- Sellos: 153 entradas, 0 problemas. No hay claves ni datos en el commit.
- Fechas en UTC, y los segundos de Yahoo pasan a la fecha de Nueva York. Yahoo debe decir USD, o se detiene.
- Costos, benchmarks y sobreajuste no aplican todavía: aquí no se calcula ningún resultado, y la regla y los umbrales quedaron fijos antes de abrir precios.

## Veredicto

**Pedir cambios**, solo por M1. Hay que arreglarlo antes de la descarga, porque es única y después ya no se puede corregir sin otra decisión. Recomiendo agregar en el mismo cambio la frase de B1.

No corrí la suite completa, como se pidió.
