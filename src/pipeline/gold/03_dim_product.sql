-- ============================================================
-- GOLD · dim_product
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_product (
  CONSTRAINT clave_presente EXPECT (product_sk IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por producto (product_id).'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(p.product_id AS STRING), '_nulo_')) AS product_sk,
  p.product_id,

  -- La MISMA expresion que silver.int_items_enriquecidos
  coalesce(c.categoria_en, p.categoria, 'sin_categoria') AS categoria,

  p.peso_g,
  p.largo_cm,
  p.alto_cm,
  p.ancho_cm,
  p.n_fotos
FROM silver.stg_products AS p
LEFT JOIN silver.stg_category_translation AS c ON p.categoria = c.categoria_pt;
