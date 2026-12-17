-- ============================================================
-- SILVER · sellers_historia  (SCD tipo 2)
-- Historia de vendedores. AUTO CDC cierra la version vieja
-- (__END_AT) y abre la nueva (__START_AT) cada vez que llega un
-- lote con cambios.
--
-- Lo UNICO irrecuperable del proyecto: un refresco completo del
-- pipeline la vaciaria y la historia no vuelve a llegar.
-- 'pipelines.reset.allowed' = 'false' la protege (y tambien a
-- bronze.sellers_cambios) del refresco completo.
-- ============================================================

-- Vista temporal del pipeline: tipa los cambios antes del CDC.
-- No se publica en Unity Catalog; solo existe dentro del pipeline.
CREATE TEMPORARY VIEW sellers_cambios_tipados AS
SELECT
  seller_id,
  seller_zip_code_prefix           AS codigo_postal,
  initcap(trim(seller_city))       AS ciudad,
  upper(trim(seller_state))        AS estado,
  try_to_timestamp(actualizado_en) AS actualizado_en
FROM STREAM(bronze.sellers_cambios);

CREATE OR REFRESH STREAMING TABLE silver.sellers_historia
COMMENT 'Grano: una fila por version de vendedor (seller_id + __START_AT). SCD tipo 2.'
TBLPROPERTIES ('capa' = 'silver', 'pipelines.reset.allowed' = 'false');

CREATE FLOW sellers_historia_cdc AS AUTO CDC INTO silver.sellers_historia
FROM STREAM(sellers_cambios_tipados)
KEYS (seller_id)
SEQUENCE BY actualizado_en
STORED AS SCD TYPE 2;
