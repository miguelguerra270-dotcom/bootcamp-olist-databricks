-- ============================================================
-- SILVER · int_pedidos_enriquecidos
-- El modelo central. Las reglas de negocio viven AQUI y solo aqui:
-- si es_pedido_valido se escribiera en cada hecho, dos areas
-- acabarian dando cifras distintas del mismo indicador.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_pedidos_enriquecidos (
  CONSTRAINT entrega_posterior_a_compra EXPECT (fecha_entrega IS NULL OR fecha_entrega >= fecha_compra)
)
COMMENT 'Grano: una fila por pedido (order_id) con medidas preagregadas y las tres reglas de negocio.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH pedidos  AS (SELECT * FROM silver.stg_orders),
     clientes AS (SELECT * FROM silver.stg_customers),
     items    AS (SELECT * FROM silver.int_items_por_pedido),
     pagos    AS (SELECT * FROM silver.int_pagos_por_pedido),
     resenas  AS (SELECT * FROM silver.int_resenas_por_pedido),

unido AS (
  SELECT
    p.order_id,
    c.customer_id,
    c.codigo_postal AS codigo_postal_cliente,
    c.estado        AS estado_cliente,

    p.estado_pedido,
    p.fecha_compra,
    p.fecha_entrega,
    p.fecha_estimada,

    -- Cero no es lo mismo que ausencia: coalesce en TODAS las medidas
    coalesce(i.n_items, 0)        AS n_items,
    coalesce(i.venta_neta, 0)     AS venta_neta,
    coalesce(i.coste_flete, 0)    AS coste_flete,
    coalesce(i.ingreso_total, 0)  AS ingreso_total,
    coalesce(g.importe_pagado, 0) AS importe_pagado,
    r.puntuacion_media

  -- LEFT JOIN por defecto: un pedido sin resena sigue siendo un pedido
  FROM pedidos AS p
  LEFT JOIN clientes AS c ON p.customer_pedido_id = c.customer_pedido_id
  LEFT JOIN items    AS i ON p.order_id = i.order_id
  LEFT JOIN pagos    AS g ON p.order_id = g.order_id
  LEFT JOIN resenas  AS r ON p.order_id = r.order_id
)

SELECT
  *,

  -- REGLA 1: pedido valido
  estado_pedido NOT IN ('canceled', 'unavailable') AS es_pedido_valido,

  -- REGLA 2: entrega con retraso
  CASE
    WHEN fecha_entrega IS NULL          THEN NULL
    WHEN fecha_entrega > fecha_estimada THEN TRUE
    ELSE FALSE
  END AS entrega_con_retraso,

  -- REGLA 3: dias de entrega
  datediff(DAY, fecha_compra, fecha_entrega) AS dias_entrega
FROM unido;
