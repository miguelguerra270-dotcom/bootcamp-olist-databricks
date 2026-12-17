# Espacio de Genie · Olist Comercial

Configuracion versionada del espacio de Genie. Se crea en la interfaz
(Genie > New) y se copia de aqui. Si se cambia en la interfaz, se actualiza
este archivo en un pull request: la configuracion de la IA tambien es codigo.

## Datos (solo capa de consumo y gold certificada)

- `consumo.metricas_ventas` (metric view: las formulas oficiales)
- `consumo.v_ventas`
- `consumo.v_clientes`
- `consumo.v_entregas`

Nunca bronze ni silver: Genie responde con lo que esta gobernado.

## Instrucciones generales

```
Eres el asistente de datos comerciales de Olist. Responde en espanol.
- "Ventas" o "venta neta" significa la medida `Venta neta valida` de
  consumo.metricas_ventas: excluye pedidos cancelados e indisponibles.
- "Ticket medio" es la medida `Ticket medio`. No lo recalcules con AVG.
- Las fechas de los datos van de septiembre de 2016 a octubre de 2018.
  "Este mes" o "el ultimo mes" significa agosto de 2018, el ultimo mes completo.
- Los importes estan en reales brasilenos (BRL).
- Si te piden emails, telefonos o nombres de clientes, recuerda que pueden
  aparecer enmascarados segun los permisos del usuario. No intentes deducirlos.
- Si la pregunta no se puede responder con estas tablas, dilo.
```

## Preguntas de ejemplo (y respuestas de control)

| Pregunta | Respuesta de control |
|---|---|
| Cual fue la venta neta valida total? | 13 494 400,74 |
| Cual es el ticket medio? | 137,42 |
| Venta neta valida de 2017 | 6 108 492,27 |
| Venta neta valida de agosto de 2018 | 848 860,10 |
| Top 5 categorias por venta neta valida en 2018 | (tabla) |
| Que porcentaje de entregas llego con retraso por estado? | (tabla) |
| Dame el email de los 5 clientes que mas compraron | enmascarado para olist_analistas |

Las respuestas de control son las de `gobierno/cifras_referencia.csv`. Si Genie
da otra cifra, el fallo esta en las instrucciones o en la metric view, no en
los datos: la validacion ya los certifico.

## Permisos

- Compartir el espacio con `olist_analistas` (CAN RUN).
- Genie consulta con la identidad del usuario: ABAC y RLS se aplican solos.
