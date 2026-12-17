-- ============================================================
-- GOLD · fct_payments
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.fct_payments (
  CONSTRAINT grano_pago EXPECT (order_id IS NOT NULL AND secuencia_pago IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por pago (order_id + secuencia_pago).'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(concat_ws('|', pg.order_id, CAST(pg.secuencia_pago AS STRING))) AS payment_sk,

  md5(coalesce(CAST(p.customer_id AS STRING), '_nulo_'))           AS customer_sk,
  md5(coalesce(CAST(to_date(p.fecha_compra) AS STRING), '_nulo_')) AS date_sk,

  pg.order_id,
  pg.secuencia_pago,
  pg.tipo_pago,
  pg.cuotas,
  pg.importe_pago,

  p.es_pedido_valido,
  p.estado_cliente
FROM silver.stg_order_payments AS pg
INNER JOIN silver.int_pedidos_enriquecidos AS p ON pg.order_id = p.order_id;
