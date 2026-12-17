-- ============================================================
-- SILVER · stg_sellers
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_sellers
COMMENT 'Grano: una fila por vendedor (seller_id).'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.sellers
)
SELECT
  seller_id,
  seller_zip_code_prefix     AS codigo_postal,
  initcap(trim(seller_city)) AS ciudad,
  upper(trim(seller_state))  AS estado,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
