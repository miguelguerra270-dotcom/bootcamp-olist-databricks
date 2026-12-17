-- ============================================================
-- SILVER · int_items_por_pedido
-- Preagregar al grano de pedido ANTES de unir: defensa contra la
-- trampa de abanico (3 items x 2 pagos = 6 filas e importes inflados).
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_items_por_pedido
COMMENT 'Grano: una fila por pedido con items (order_id).'
TBLPROPERTIES ('capa' = 'silver')
AS
SELECT
  order_id,
  count(*)                   AS n_items,
  count(DISTINCT product_id) AS n_productos_distintos,
  count(DISTINCT seller_id)  AS n_vendedores,
  sum(precio)                AS venta_neta,
  sum(flete)                 AS coste_flete,
  sum(precio) + sum(flete)   AS ingreso_total
FROM silver.stg_order_items
GROUP BY order_id;
