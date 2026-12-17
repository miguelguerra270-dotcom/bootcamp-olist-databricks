-- ============================================================
-- GOLD · fct_delivery
-- Dos claves de fecha (compra y entrega) hacia la misma dim_date:
-- en el modelo semantico una relacion queda activa y la otra no.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.fct_delivery (
  CONSTRAINT grano_pedido EXPECT (order_id IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por pedido entregado (order_id con fecha_entrega).'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(order_id AS STRING), '_nulo_'))                 AS delivery_sk,
  md5(coalesce(CAST(customer_id AS STRING), '_nulo_'))              AS customer_sk,
  md5(coalesce(CAST(codigo_postal_cliente AS STRING), '_nulo_'))    AS geography_sk,
  md5(coalesce(CAST(to_date(fecha_compra) AS STRING), '_nulo_'))    AS date_sk,
  md5(coalesce(CAST(to_date(fecha_entrega) AS STRING), '_nulo_'))   AS date_entrega_sk,

  order_id,
  fecha_compra,
  fecha_entrega,
  fecha_estimada,

  dias_entrega,
  entrega_con_retraso,
  datediff(DAY, fecha_estimada, fecha_entrega) AS dias_desviacion,
  estado_cliente
FROM silver.int_pedidos_enriquecidos
WHERE fecha_entrega IS NOT NULL;
