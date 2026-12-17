-- ============================================================
-- BRONZE · order_payments
-- Origen: Olist / Kaggle · archivo olist_order_payments_dataset.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.order_payments (
  CONSTRAINT clave_presente EXPECT (order_id IS NOT NULL)
)
COMMENT 'Grano: una fila por pago (order_id + payment_sequential). Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'olist_order_payments_dataset.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/order_payments/',
  format => 'csv',
  header => TRUE,
  schema => 'order_id STRING, payment_sequential STRING, payment_type STRING, payment_installments STRING, payment_value STRING'
);
