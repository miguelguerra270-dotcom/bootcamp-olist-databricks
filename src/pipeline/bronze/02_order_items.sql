-- ============================================================
-- BRONZE · order_items
-- Origen: Olist / Kaggle · archivo olist_order_items_dataset.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.order_items (
  CONSTRAINT clave_presente EXPECT (order_id IS NOT NULL AND order_item_id IS NOT NULL)
)
COMMENT 'Grano: una fila por linea de pedido (order_id + order_item_id). Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'olist_order_items_dataset.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/order_items/',
  format => 'csv',
  header => TRUE,
  schema => 'order_id STRING, order_item_id STRING, product_id STRING, seller_id STRING, shipping_limit_date STRING, price STRING, freight_value STRING'
);
