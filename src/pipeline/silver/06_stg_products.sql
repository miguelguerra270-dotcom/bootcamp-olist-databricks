-- ============================================================
-- SILVER · stg_products
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_products
COMMENT 'Grano: una fila por producto (product_id). Corrige la errata lenght del origen.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.products
)
SELECT
  product_id,
  nullif(trim(product_category_name), '') AS categoria,

  -- El origen escribe "lenght". Se corrige aqui y la errata no
  -- vuelve a aparecer en ninguna capa posterior.
  CAST(product_name_lenght        AS INT) AS longitud_nombre,
  CAST(product_description_lenght AS INT) AS longitud_descripcion,

  CAST(product_photos_qty AS INT) AS n_fotos,
  CAST(product_weight_g   AS INT) AS peso_g,
  CAST(product_length_cm  AS INT) AS largo_cm,
  CAST(product_height_cm  AS INT) AS alto_cm,
  CAST(product_width_cm   AS INT) AS ancho_cm,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
