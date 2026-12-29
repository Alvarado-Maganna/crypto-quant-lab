# Comprobación corta del commit bdd578de69e1f80f2130806338bb743b9f9e3eca (contra 1eb2a2910707412d7ec78ebe1ac172107d1e8991)

Solo datos inventados. No edité el repositorio, no abrí ningún precio real y no hice la corrida completa. Usé una copia temporal con semillas raíz 1, 5 y 77, nunca la de la corrida. Las rutas son relativas al repositorio.

**Resultado: 0 STOP, 0 altos, 1 medio, 7 bajos.** El cálculo y la decisión de 2-3 y 2-4 son correctos y hacen lo que dice el diseño.

**El medio (M1)** es una frase vieja de S6 que contradice el nuevo límite. No cambia ningún número ni la decisión de este estudio. Sí deja dos lecturas opuestas de la regla para 6-12 y 2-7. Si la condición para correr es "ningún medio que toque una regla", eso lo decide el dueño; yo no lo doy por resuelto.

## Lo que hay que saber primero

- **Con el límite de antes (10 %), 2-4 esperaría casi seguro.** Con 15 % puede pasar. En mis casos, su peor mundo de suerte da 14.2 a 14.8 % (extremo superior 14.7 a 15.3), según el percentil.
- **2-3 sigue esperando.** "year" le da ventaja, así que esos casos son de mérito. Lo deciden los de 6 meses, con cerca de 46 % (revisión anterior).

## Hallazgos

### Medio

**M1. S6 se contradice sobre 6-12 y 2-7.** `experiments/phase-9-strong-design.md`, S6, última línea.

- Esa línea quedó de la versión 1: "Nothing here makes a door easier, and nothing changes for 6-12 and 2-7, which wait."
- El punto 1 de la misma sección dice lo contrario: el límite de 15 % "makes the door easier" y "is the same for the four ideas".
- Con las cifras ya guardadas en `experiments/phase-9-fallen-bar/tables.md`, 15 % cambia la puerta abierta de las dos:

| Idea | Con 10 % | Con 15 % | Extremo superior en ese paso |
|---|---|---|---|
| 2-7 | ninguno | 97.5 | 12.51 % |
| 6-12 | ninguno | 99 | 12.51 % |

- El texto dice que el dueño subió el límite después de ver esos resultados, pero no dice que con eso las dos dejan de esperar. Solo lo remite a la lista sellada. Un lector honesto necesita saberlo aquí.
- **¿Qué cambia?** Ningún número y no la decisión de 2-3 ni de 2-4: el código no usa esa frase. Sí es una contradicción en una regla escrita, la de 6-12 y 2-7.
- **Arreglo mínimo:** cambiar la línea por algo como: "Only the limit of the open door is easier than before. By the tables already saved, with 15 % the open door of 2-7 would have the percentile 97.5 and that of 6-12 the 99; with 10 % both had none. This study does not decide it: the sealed list does."

### Bajos

- **B1. Falta decir qué hace el nuevo límite con 2-4.** S8 da 14.3 a 14.9 % y dice "coin toss", pero no que con 10 % la puerta abierta quedaría en "none". `tables.md` lo mostrará. Basta una frase en S8.
- **B2. "Coin toss" también vale para "indications".** S8 solo dice que 2-4 "may lose" esa etiqueta. Medí 9.6 a 9.9 % en el peor caso, y con 20,000 mundos hace falta cerca de 9.6 % o menos. Perderla es al menos tan probable como conservarla (estimado).
- **B3. El hallazgo B3 de la revisión anterior no tiene respuesta en el texto.** Decía que quitar los casos casi empatados puede dejar fuera pases por suerte. La columna con margen de 0.05 ayuda a verlo, pero falta la frase.
- **B4. S8 da la cifra de "year" para 2-7 solo con percentil 99.** Con 15 % importa el 97.5. Lo medí con 5,000 mundos, puerta abierta: el peor extremo superior es 11.7 % con 97.5 y 9.9 % con 99. Cabe bajo 15 %. No repetí la cifra de 6-12.
- **B5. Las horas no dicen su zona horaria,** y el repositorio usa UTC. Además, ningún commit guarda la decisión de las 12:58 antes de la revisión: el diseño de las 12:55 (-0600) aún decía 10 %, y el 15 % aparece en el commit de las 14:08. El orden es posible, pero en el repositorio descansa en la palabra del dueño y del autor. Conviene escribir la zona.
- **B6. "S1 to S7 were written before any figure" ya solo vale para la versión 1.** Más abajo S8 explica los cambios, así que no engaña. Basta agregar "of version 1".
- **B7. Cinco errores plantados no los atrapó ninguna prueba.** Están en la pregunta 6. Leí esas líneas y hoy están bien.

## Las dos decisiones [owner]: qué implican

- **Límite de 15 %.** Acepta hasta 15 de cada 100 pases por suerte en el peor mundo, en vez de 10. Le abre a 2-4 una posibilidad que con 10 % casi no tendría. No cambia a 2-3. Con las tablas guardadas, también dejaría pasar a 2-7 y a 6-12 a la puerta abierta, con un percentil más alto.
- **"Larga" incluye un año.** Endurece la prueba de 2-4, que pasa de casi seguro conservar sus percentiles a quedar en el borde. A 2-3 le reconoce mérito en esas caídas, pero no la salva.

## Respuestas a las preguntas

**1. ¿Está resuelto o contestado cada hallazgo de antes?** Sí, salvo B3.

| Hallazgo | Estado |
|---|---|
| A1 | Resuelto: 25 casos de "year", contado en S2 y S8 |
| M1 | Resuelto en Limits |
| B1, B2 | Contestados en S8, "About 2-3" |
| B3 | Sin respuesta directa |
| B4 | Corregido en S5 |
| B5 | Resuelto: la prueba nueva atrapa el error |
| B6 | Contestado en Limits |

**2. ¿Los casos nuevos hacen lo que dice S2? ¿Los 116 de antes siguen igual?** Sí a las dos.

- "year" tiene 12 meses a -4 %, con bonos tranquilos en 2-4, y conserva la media de largo plazo. Son 15 casos de 2-3 y 10 de 2-4, en las posiciones 116 a 140.
- Corrí los 116 casos con la versión vieja y con la nueva (semilla raíz 1, 300 mundos para contar y 200 para medir). Los resultados son idénticos byte por byte.
- Las cuentas del texto están bien: la caída sumada es de cerca de 39 % y hay una crisis cada 7 años, más o menos.

Mis cifras del peor caso de 2-4 ("unequal, year, 1.2"), con el extremo superior entre paréntesis:

| Mundos y semilla | Abierta 95 | Abierta 97.5 | Abierta 99 | Indications 90 | Indications 99 |
|---|---|---|---|---|---|
| 20,000, raíz 5 | 14.8 (15.3) | 14.7 (15.2) | 14.2 (14.7) | 9.9 (10.3) | 9.6 (10.0) |
| 8,000, raíz 77 | 14.3 (15.1) | 14.1 (14.9) | 13.7 (14.5) | 9.9 (10.5) | 9.7 (10.3) |
| S8 (autor, 8,000) | 14.9 (15.7) | - | 14.3 (15.1) | 10.0 (10.6) | 9.8 (10.4) |

Se parecen a las de S8, dentro del ruido. Los diez casos de 2-4 son de suerte: la ventaja va de -0.19 a -0.39. En 2-3, los 15 son de mérito, de +0.06 a +0.22 (3,000 mundos por caso). No repetí la cifra de S8 con -3 % al mes.

**3. ¿El código aplica los dos límites? ¿Lo dice `tables.md`?** Sí. Usa 15 % para la puerta abierta y 10 % para "indications", siempre con el extremo superior. `tables.md` tiene una columna "Limit" por fila y otra, solo informativa, con 10 % para las dos. `decision.json` guarda los dos límites.

**4. ¿El texto dice claro que se facilitó el límite?** Sí: que es más fácil, quién lo decidió, cuándo, después de ver qué, y por qué. Falta el efecto: en 6-12 y 2-7 (M1) y en 2-4 (B1).

**5. ¿Algún texto contradice el diseño de forma que cambie esta decisión?** No.

- `experiments/phase-9-fallen-design.md` (F6) y sus tablas usan 10 % para 6-12 y 2-7. Eso toca a la lista sellada, no a este estudio.
- `experiments/phase-9-m1-design.md` (T7) usó 10 % para elegir la puerta. El protocolo (OD2) pide percentil 95 o más y no menciona ese límite, así que la puerta del protocolo no cambia.
- `CLAUDE.md` dice que ningún umbral cambia después de ver resultados. En 6-12 y 2-7, el nuevo límite se aplicaría a un estudio ya terminado. La lista sellada debe decirlo de frente.

**6. ¿Las pruebas atrapan errores plantados?** Atrapan 17 de 22. Las 20 pruebas del archivo pasan; no corrí la suite completa.

- **Atrapados, entre otros:** duración y tamaño de "year", bonos que caen, casos en otro orden, límites cambiados entre sí, un solo límite para las dos calificaciones, y usar la proporción en vez del extremo superior.
- **No atrapados:**
  1. Intercambiar las dos últimas columnas informativas de `tables.md`.
  2. Quitar la fila "year" de la tabla de crisis.
  3. Guardar en `limit_10` de `decision.json` la decisión de 15 %.
  4. Guardar un solo límite de 0.10 en `decision.json`.
  5. Quitar la volatilidad extra a los meses 7 a 12 de "year". Este sí cambiaría números si ocurriera.
- **Arreglo mínimo:** revisar la volatilidad en todos los meses de la crisis, y usar en la prueba del corredor un caso con 12 %, donde 10 y 15 % den respuestas distintas.

## Lo que está bien

- El cambio de código es pequeño y no toca los pesos, los costos ni la calificación. No aparece ningún uso de datos futuros.
- Los mundos para medir la ventaja y para contar siguen separados.
- No hay claves ni datos reales. Todo está en inglés.

## Veredicto

**Aprobado en código y cálculo. En el texto, pido corregir M1.** Los bajos pueden ir en el mismo cambio y ninguno mueve la decisión de este estudio. Si se corrige algo, cambia el commit con el que se lanza la corrida.

Límites de esta comprobación: mis casos tienen de 3,000 a 20,000 mundos. Muestran que 2-4 está en el borde, no de qué lado va a caer.
