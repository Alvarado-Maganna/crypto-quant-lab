# Ideas para después del plan B — anotadas al cerrar el M4 (Fase 6)

> Escrito el 2026-12-16, **después** de ver los resultados de las fichas 31–33 y **antes** de empezar el plan B. Son ideas,
> no decisiones: no cambian el plan v1.1, la ruta, las etiquetas ni el contador. Las fichas 31–33 siguen en "nada" y no se
> recalifican. Para usar cualquiera hace falta una versión nueva del plan, escrita antes de ver los datos que toque.

## Orden que propuso Claude y aceptó el usuario

1. **Plan B** (BTC + ETH, velas 1d), con la vara actual. Ya estaba fijado.
2. **Revisar la vara** con datos inventados, antes de cualquier prueba nueva.
3. **Plan C**: re-pivote. Candidatos abajo.
4. **Plan E**: lo que salga después. Sin definir.

## Idea 1 · Revisar la vara (idea del usuario)

- **Duda:** ¿la vara rechaza demasiadas estrategias con ventaja real?
- **Cómo:** inventar estrategias con ventaja conocida y otras sin ninguna, pasarlas por las reglas actuales y contar dos
  errores: buenas rechazadas y malas aceptadas. Solo datos inventados.
- **Qué mirar:** (a) contar los N intentos como independientes, aunque se parezcan; (b) usar el menor de los dos DSR;
  (c) el percentil contra el mejor de N al azar; (d) la regla "mixta" para estrategias que pasan mucho tiempo fuera.
- **Reglas:** fijar antes cuántos errores de cada tipo se aceptan. La vara nueva, si la hay, vale solo para pruebas nuevas.
  Nunca se prueba "a ver si con esta pasa la 33".
- **Riesgo declarado:** la idea nació al ver la ficha 33 (DSR ≤ 0.690 con V (b); 0.995 con V (a); mixta; percentil 14.9
  contra el mejor de 54). Con el DSR más suave seguiría en "nada", por ser mixta y por el percentil.

## Idea 2 · Probar rupturas en varias monedas (idea de Claude)

- **Por qué:** lo que falta es información nueva. Más monedas la dan; más operaciones sobre los mismos años, casi no.
- **Cuidados:** muchas monedas se mueven con BTC (regla del traslape); incluir las que ya no cotizan, para no elegir solo
  sobrevivientes; fijar la lista antes de ver precios; contador por moneda; costos más altos en monedas chicas.

## Idea 3 · Velas de 1 hora (idea del usuario)

- **A favor:** más operaciones.
- **En contra:** los años son los mismos, así que el error del Sharpe casi no baja; suben los costos. Cuenta rápida, sin
  medir: si F4.3 operara 4 veces más que a 4h, gastaría ~22 % (55/20) y ~47 % (20/10) al año; el tope es 25 %.
- **Condición para abrirla:** una hipótesis propia de esa escala, escrita antes. Ejemplo: el precio se comporta distinto
  alrededor de las horas de cobro del funding. "A ver si ahora sale" no es hipótesis.
- **Ojo:** el plan v1.1 solo abría 1h si una ficha fallaba (b) y pasaba (c); no pasó. El notebook 12 ya vio SMA(20) a 1h.

## Pregunta abierta · ¿Congelar la 33 y verla con datos futuros?

- **La pregunta:** ¿conviene congelar la regla `donchian_55_20` en 4h tal como está, sin tocar nada, y medirla después con
  datos futuros, sin dinero?
- **A favor:** es la prueba más honesta: nadie ha visto esos datos.
- **En contra:** un año da muy poca información (error del Sharpe de alrededor de ±1), así que podría no resolver nada.
- **Por decidir:** si una regla con etiqueta "nada" puede usar el holdout (una apertura por regla congelada, no antes del
  2027-12-01) y cuántas reglas pueden hacerlo.
- **Mientras tanto:** no se mira cómo le va desde 2025-12-01 y no se prueba ninguna variante.
