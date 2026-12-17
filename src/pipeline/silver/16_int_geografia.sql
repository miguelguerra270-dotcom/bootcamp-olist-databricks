-- ============================================================
-- SILVER · int_geografia
-- El universo NO es geolocation: es todo prefijo al que algun
-- hecho vaya a apuntar. Unos cientos de prefijos de cliente no
-- estan en geolocation.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_geografia
COMMENT 'Grano: una fila por prefijo postal (codigo_postal), union de geolocation, clientes y vendedores.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH universo AS (
  SELECT codigo_postal FROM silver.stg_geolocation
  UNION DISTINCT
  SELECT codigo_postal FROM silver.stg_customers
  UNION DISTINCT
  SELECT codigo_postal FROM silver.stg_sellers
)

SELECT
  u.codigo_postal,
  g.lat,
  g.lng,
  coalesce(g.ciudad, 'sin_ciudad') AS ciudad,
  coalesce(g.estado, 'ND')         AS estado,

  -- Deja a la vista que el prefijo no tiene coordenadas
  g.codigo_postal IS NOT NULL AS tiene_coordenadas
FROM universo AS u
LEFT JOIN silver.stg_geolocation AS g ON u.codigo_postal = g.codigo_postal;
