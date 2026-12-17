-- ============================================================
-- SILVER · stg_order_payments
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_order_payments (
  CONSTRAINT tipo_pago_conocido EXPECT (tipo_pago IN ('credit_card', 'boleto', 'voucher', 'debit_card', 'not_defined'))
)
COMMENT 'Grano: una fila por pago (order_id + secuencia_pago). Un pedido puede tener varios pagos.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.order_payments
)
SELECT
  order_id,
  CAST(payment_sequential AS INT) AS secuencia_pago,
  lower(trim(payment_type))       AS tipo_pago,

  -- El origen trae cuotas = 0 en algunas filas de voucher.
  -- Un pago existe: minimo una cuota.
  greatest(coalesce(CAST(payment_installments AS INT), 1), 1) AS cuotas,

  CAST(payment_value AS DECIMAL(12, 2)) AS importe_pago,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
