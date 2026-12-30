# Revisión corta del commit b16f0b10539c5610cd96e88521007c762f1aeba7 (feat/phase-9-2-7, solo lo que cambió desde 08d08fbee424cb432fe676a8b40e42b4918b892f)

**Resultado: 0 STOP, 0 altos, 0 medios, 4 bajos. Veredicto: aprobar.**

No abrí precios, no lancé la descarga ni el conteo real, y no edité el repositorio. Todo lo probé con datos inventados, en copias fuera de él.

## 1. ¿Está resuelto M1?

**Sí, con la regla de la Fase 8 (95 % de las sesiones y algún dividendo), en las dos fuentes.** Medido:

| Respuesta inventada | Resultado |
|---|---|
| Yahoo con solo 300 filas | No se guarda |
| Yahoo con 6 % de cierres vacíos | No se guarda |
| Tiingo sin los últimos 380 días | No se guarda |
| Tiingo con 300 filas, o sin dividendos; Yahoo sin dividendos | No se guarda (pruebas del commit) |
| Tiingo sin los últimos 370 días, sin los primeros 300 o con un hueco de 300 | **Se guarda** y el conteo se detiene (L1) |
| Tiingo con un solo dividendo | **Se guarda** (L1) |

**¿Es correcto pedir solo el cierre?** Sí, para el conteo. De los precios, la señal solo usa el cierre, y "cierre válido" significa lo mismo en la descarga y en el conteo: finito y mayor que 0. Con todas las aperturas, máximos y mínimos de un fondo vacíos, los dos conteos salieron iguales. Para lo que viene después, ver L2.

## 2. ¿Están resueltos B1, B2, B3, B4 y B6?

- **B1, sí.** W4 y G1 dicen que la tabla se lee de arriba abajo y decide la primera fila que se cumple. El código sigue ese orden.
- **B2, sí.** Si falla el disco, la carpeta parcial se borra.
- **B3, a medias.** La prueba nueva detecta si se escribe directo en la carpeta final. Quitar la última revisión de fechas sigue sin detectarse (L3).
- **B4, sí.** La nota ya nombra el error grande en pocos meses de una fuente.
- **B6, sí.** Un conteo que se detiene no decide nada, y la auditoría completa va primero. La nota, la enmienda y el código no se contradicen (un detalle de redacción en L4).

## 3. ¿Se rompió algo? ¿Puede salir un precio o la clave?

No encontré nada roto. El mensaje nuevo solo lleva la fuente, el fondo, el caso y dos conteos de días. Puse un texto en lugar del cierre y solo salieron el tipo de error y la línea. La clave no llega a ese mensaje. La señal, el conteo, los límites y `src/data/funds.py` no cambiaron.

## Hallazgos (todos bajos, ninguno bloquea)

- **L1. Hasta 5 % de días puede faltar, también seguidos** (unas 374 sesiones, año y medio). Entonces se guarda, el conteo se detiene y toca la auditoría completa, sin poder repetir la descarga. Tampoco se ve si faltan casi todos los dividendos, porque basta uno. Es la misma regla de la Fase 8, y la nota ya dice qué pasa si el conteo se detiene, así que no permite una decisión falsa por sí sola. Mejora opcional: comprobar antes de guardar que cada mes tiene su cierre de fin de mes, sin mostrar valores.
- **L2. Las aperturas pueden faltar sin aviso.** El conteo no las usa, pero la lista sellada opera a la apertura (PF4). Si 2-7 llega a 30 o más, las reglas de la auditoría completa deben revisarlas, y quizá haga falta otra descarga con otro permiso.
- **L3. La última revisión de fechas antes del disco sigue sin prueba propia** (`scripts/download_phase9_27.py`, `save`). Es una segunda barrera: las fechas ya se revisan al leer cada respuesta, y eso sí tiene pruebas.
- **L4. Redacción de la primera fila de W4.** Dice "not as W2 says", pero el conteo también se detiene por un sha256 distinto (W1) o un dividendo no válido. G1 dice "a count that stops" y cubre todo, con el mismo resultado.

## Pruebas

- `tests/test_weak_signal.py`: pasan las 25.
- Planté 10 errores en la descarga, y las pruebas de respuestas malas, incompletas y disco detectaron 9. El otro es L3.
- Sellos: 153 entradas, 0 problemas. No hay claves ni datos en el commit, y no existen todavía `data/phase9_27` ni la carpeta del conteo.
- No corrí la suite completa.

## Veredicto

**Aprobar.** Ningún hallazgo cambia un número, una regla o una decisión.
