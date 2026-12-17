-- ============================================================
-- SILVER · int_resenas_por_pedido
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_resenas_por_pedido
COMMENT 'Grano: una fila por pedido con resenas (order_id).'
TBLPROPERTIES ('capa' = 'silver')
AS
SELECT
  order_id,
  count(*)                      AS n_resenas,
  avg(puntuacion)               AS puntuacion_media,
  min(puntuacion)               AS puntuacion_minima,
  min(fecha_resena)             AS primera_resena,
  count_if(puntuacion <= 2) > 0 AS tiene_resena_negativa
FROM silver.stg_order_reviews
GROUP BY order_id;
