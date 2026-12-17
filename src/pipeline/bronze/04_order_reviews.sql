-- ============================================================
-- BRONZE · order_reviews
-- Origen: Olist / Kaggle · archivo olist_order_reviews_dataset.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.order_reviews (
  CONSTRAINT clave_presente EXPECT (review_id IS NOT NULL)
)
COMMENT 'Grano: una fila por resena tal como llega; el origen repite review_id. Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'olist_order_reviews_dataset.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/order_reviews/',
  format => 'csv',
  header => TRUE,
  multiLine => TRUE,
  escape => '"',
  schema => 'review_id STRING, order_id STRING, review_score STRING, review_comment_title STRING, review_comment_message STRING, review_creation_date STRING, review_answer_timestamp STRING'
);
