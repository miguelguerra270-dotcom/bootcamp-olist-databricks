-- ============================================================
-- BRONZE · customers
-- Origen: Olist / Kaggle · archivo olist_customers_dataset.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.customers (
  CONSTRAINT clave_presente EXPECT (customer_id IS NOT NULL)
)
COMMENT 'Grano: una fila por cliente-pedido (customer_id). Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'olist_customers_dataset.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/customers/',
  format => 'csv',
  header => TRUE,
  schema => 'customer_id STRING, customer_unique_id STRING, customer_zip_code_prefix STRING, customer_city STRING, customer_state STRING'
);
