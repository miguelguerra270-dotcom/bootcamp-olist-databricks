-- ============================================================
-- SILVER · stg_order_items
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_order_items (
  CONSTRAINT precio_no_negativo EXPECT (precio >= 0),
  CONSTRAINT flete_no_negativo  EXPECT (flete >= 0)
)
COMMENT 'Grano: una fila por linea de pedido (order_id + numero_item). Importes en DECIMAL(12,2).'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.order_items
)
SELECT
  order_id,

  -- No es una clave: es el ordinal de la linea dentro del pedido.
  CAST(order_item_id AS INT) AS numero_item,

  product_id,
  seller_id,

  try_to_timestamp(shipping_limit_date) AS fecha_limite_envio,

  -- DECIMAL y no DOUBLE: el dinero no admite errores de redondeo
  -- binario. El contraste de tres capas lo exige al centimo.
  CAST(price         AS DECIMAL(12, 2)) AS precio,
  CAST(freight_value AS DECIMAL(12, 2)) AS flete,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
