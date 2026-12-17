-- ============================================================
-- GOLD · dim_geography
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_geography
COMMENT 'Grano: una fila por prefijo postal (codigo_postal).'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(codigo_postal AS STRING), '_nulo_')) AS geography_sk,
  codigo_postal,
  ciudad,
  estado,
  lat,
  lng,
  tiene_coordenadas
FROM silver.int_geografia;
