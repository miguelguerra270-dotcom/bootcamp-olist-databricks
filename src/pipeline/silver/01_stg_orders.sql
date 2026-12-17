-- ============================================================
-- SILVER · stg_orders
-- Renombrar, tipar y limpiar. Relacion 1:1 con bronze.orders.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_orders (
  CONSTRAINT fecha_compra_valida EXPECT (fecha_compra IS NOT NULL),
  CONSTRAINT estado_conocido     EXPECT (estado_pedido IN ('delivered', 'shipped', 'canceled', 'unavailable',
                                                           'invoiced', 'processing', 'created', 'approved'))
)
COMMENT 'Grano: una fila por pedido (order_id). Fechas tipadas; customer_pedido_id identifica el PEDIDO, no a la persona.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.orders
)
SELECT
  order_id,

  -- El MISMO renombrado que en stg_customers. Si falta aqui, el
  -- join de int_pedidos_enriquecidos no encuentra la columna.
  customer_id AS customer_pedido_id,

  lower(trim(order_status)) AS estado_pedido,

  -- Entraron como texto por politica de bronze: se convierten aqui.
  -- try_to_timestamp devuelve NULL en vez de abortar el refresco.
  try_to_timestamp(order_purchase_timestamp)      AS fecha_compra,
  try_to_timestamp(order_approved_at)             AS fecha_aprobacion,
  try_to_timestamp(order_delivered_carrier_date)  AS fecha_envio,
  try_to_timestamp(order_delivered_customer_date) AS fecha_entrega,
  try_to_timestamp(order_estimated_delivery_date) AS fecha_estimada,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
