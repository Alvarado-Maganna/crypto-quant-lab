# Revisión corta del arreglo del conteo de 6-12 (Fase 9)

Commit revisado: `eef9111508116a734a9a7c93c58c911145afd840`, solo lo que cambió desde `5982dc157f4322c3a3e7bdceb80088704208f684`, rama `feat/phase-9-6-12`.

No edité el repositorio, no lancé la descarga, no abrí precios, ganancias ni tasas, no corrí el conteo y no busqué resultados publicados. Todo lo que probé usa datos inventados. Los errores plantados y las comparaciones los hice en copias fuera del repositorio.

## Veredicto: aprobar

**0 STOP, 0 altos, 0 medios, 2 bajos.** No hay problemas que bloqueen.

## 1. ¿Desapareció M1?

**Sí.**

- `src/basket_grade.py`, `src/doors.py`, `tests/test_basket_grade.py` y `tests/test_doors.py` son idénticos a los de `origin/main` (mismo identificador de Git en los cuatro).
- La descarga y el conteo no dependen de ellos. Cargué los dos programas y ninguno de esos módulos se cargó, ni directa ni indirectamente.
- El percentil 99 de la tarjeta queda sin programar. Es lo decidido y no afecta a este paso.

## 2. ¿Están resueltos B1 y B3?

**Sí, los dos.** Probé `read_board` y `read_shiller` con casos inventados:

| Caso | Resultado |
|---|---|
| Tasa `4.44x`, estado raro, día repetido o fecha imposible, después de octubre de 2025 | Se ignora, sin mensaje |
| 31 de octubre de 2025 | Se conserva |
| Estado desconocido (`E`) o sin estado, antes del corte | Se detiene |
| Tasa con letras, infinita o día repetido, antes del corte | Se detiene; el mensaje dice el día, no el valor |
| Estado `ND` con -9999 | Se salta, como antes |
| Fecha imposible (2026.13) en el archivo de Shiller | Se ignora |

- **Tasas (B1):** lo posterior a octubre de 2025 no se convierte, no se comprueba y no se muestra.
- **Shiller:** lo posterior no se comprueba, no se muestra y no se devuelve. Sí pasa a número en memoria antes del corte (L1).

## 3. ¿Se rompió algo que estaba bien?

**No.**

- En `src/value_signal.py` solo cambiaron las funciones `read_shiller` y `read_board`, más la lista de estados sin tasa. La señal, el umbral, S5, el corte final y el conteo tienen el mismo código. Los dos programas de `scripts/` no cambiaron.
- Comparé el lector viejo y el nuevo con 20 pares de archivos inventados bien escritos: las tablas cortadas son iguales, y el texto que se guardaría de las tasas también.
- Las fechas de Shiller de enero de 1871 a diciembre de 2027 se leen bien y terminan justo en octubre de 2025: 1858 meses, sin huecos ni repetidos.
- `tests/test_value_signal.py`: 31 pruebas pasan. No corrí la suite completa.
- Planté 14 errores en el código nuevo y en los puntos de B5 y B6. **Las pruebas detectaron los 14**, incluidos los que antes pasaban: 10 % en vez de 5 %, 8 o 40 días en vez de 14, sin mínimo de -1 %, un campo extra en `count.json` y una línea extra en pantalla.

## Hallazgos bajos (opcionales)

- **L1. Bajo. Shiller se convierte a número antes del corte.** `src/value_signal.py`, línea 136: `pd.to_numeric` se aplica a todas las filas y el corte viene en la línea 137. No puede mostrar un valor, porque lo que no es número queda vacío sin dar error. La nota pide cortar antes de comprobar, mostrar o guardar, y eso se cumple. No cambia ningún número. Arreglo, si se quiere: convertir primero solo la fecha, cortar, y luego convertir precio y ganancias.
- **L2. Bajo. Una tasa sin fecha detiene el paso con un error técnico.** `src/value_signal.py`, línea 157: si a una observación le falta `TIME_PERIOD`, sale un `TypeError` y no `DataStopped`. Se detiene igual, antes de guardar, y no muestra el valor. No tengo indicios de que ocurra en el archivo real. Arreglo: comprobar que la fecha existe y lanzar `DataStopped`.

## Lo que está bien

- Ante un dato raro anterior al corte, el lector ahora se detiene en vez de saltarlo en silencio.
- El mensaje de error nombra el día y nunca la tasa.
- Las pruebas nuevas comprueban los dos lados de cada límite: el valor que pasa y el que falla.
- El cambio no añade claves, datos ni rutas con nombre de usuario, y todo está en inglés.

Los bajos B4, B7, B8 y B9 de la revisión anterior no son parte de este arreglo y siguen como estaban.
