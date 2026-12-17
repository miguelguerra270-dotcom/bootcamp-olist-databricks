-- ============================================================
-- GOLD · dim_seller
-- Version actual (tipo 1). La historia esta en silver.sellers_historia.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_seller
COMMENT 'Grano: una fila por vendedor (seller_id), version vigente.'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(seller_id AS STRING), '_nulo_')) AS seller_sk,
  seller_id,
  codigo_postal,
  ciudad,
  estado
FROM silver.stg_sellers;
