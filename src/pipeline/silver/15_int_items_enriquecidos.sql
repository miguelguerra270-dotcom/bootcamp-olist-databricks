-- ============================================================
-- SILVER · int_items_enriquecidos
-- El puente hacia gold.fct_sales, al grano de item.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_items_enriquecidos
COMMENT 'Grano: una fila por linea de pedido (order_id + numero_item) con la categoria ya traducida.'
TBLPROPERTIES ('capa' = 'silver')
AS
SELECT
  i.order_id,
  i.numero_item,
  i.product_id,
  i.seller_id,

  -- ESTA expresion es la que hashea fct_sales y la que alimenta
  -- dim_category: si difieren, la integridad referencial se rompe.
  coalesce(c.categoria_en, p.categoria, 'sin_categoria') AS categoria,

  i.precio,
  i.flete,
  i.precio + i.flete AS importe_total

-- LEFT JOIN: unos 600 productos no tienen categoria y dos categorias
-- no estan en la traduccion. Con INNER JOIN esos items desaparecen y
-- fct_sales deja de cuadrar con 112 650 filas.
FROM silver.stg_order_items AS i
LEFT JOIN silver.stg_products             AS p ON i.product_id = p.product_id
LEFT JOIN silver.stg_category_translation AS c ON p.categoria = c.categoria_pt;
