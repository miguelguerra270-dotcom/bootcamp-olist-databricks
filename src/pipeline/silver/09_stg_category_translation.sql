-- ============================================================
-- SILVER · stg_category_translation
-- El CSV de origen trae BOM (marca de orden de bytes) en la
-- cabecera. Con el esquema explicito de bronze no afecta: la
-- cabecera se descarta y las columnas se asignan por posicion.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_category_translation
COMMENT 'Grano: una fila por categoria en portugues (categoria_pt).'
TBLPROPERTIES ('capa' = 'silver')
AS
SELECT
  trim(product_category_name)         AS categoria_pt,
  trim(product_category_name_english) AS categoria_en,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM bronze.category_translation;
