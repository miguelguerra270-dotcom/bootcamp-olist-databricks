-- ============================================================
-- GOLD · dim_category
-- Se construye desde int_items_enriquecidos, NO desde la tabla de
-- traduccion: asi contiene exactamente los valores que hashea
-- fct_sales, incluido 'sin_categoria'.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_category
COMMENT 'Grano: una fila por categoria (categoria), incluida sin_categoria.'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(categoria AS STRING), '_nulo_')) AS category_sk,
  categoria
FROM (SELECT DISTINCT categoria FROM silver.int_items_enriquecidos);
