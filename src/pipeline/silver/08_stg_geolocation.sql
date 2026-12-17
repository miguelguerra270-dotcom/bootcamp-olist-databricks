-- ============================================================
-- SILVER · stg_geolocation
-- UNICO modelo de staging que NO es 1:1: agrega un millon de filas
-- a unos 19 000 prefijos. Sin agregar, la multiplicidad se arrastra
-- a todos los joins y duplica importes en silencio.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_geolocation
COMMENT 'Grano: una fila por prefijo postal (codigo_postal). Coordenadas promediadas.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.geolocation
)
SELECT
  geolocation_zip_code_prefix AS codigo_postal,

  avg(try_cast(geolocation_lat AS DOUBLE)) AS lat,
  avg(try_cast(geolocation_lng AS DOUBLE)) AS lng,

  max(initcap(trim(geolocation_city))) AS ciudad,
  max(upper(trim(geolocation_state)))  AS estado,

  count(*) AS n_coordenadas
FROM origen
GROUP BY geolocation_zip_code_prefix;
