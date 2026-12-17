-- ============================================================
-- SILVER · int_pagos_por_pedido
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_pagos_por_pedido
COMMENT 'Grano: una fila por pedido con pagos (order_id).'
TBLPROPERTIES ('capa' = 'silver')
AS
SELECT
  order_id,
  count(*)                  AS n_pagos,
  count(DISTINCT tipo_pago) AS n_tipos_pago,
  max(cuotas)               AS cuotas_max,
  sum(importe_pago)         AS importe_pagado
FROM silver.stg_order_payments
GROUP BY order_id;
