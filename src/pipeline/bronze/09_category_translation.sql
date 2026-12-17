-- ============================================================
-- BRONZE · category_translation
-- Origen: Olist / Kaggle · archivo product_category_name_translation.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.category_translation (
  CONSTRAINT clave_presente EXPECT (product_category_name IS NOT NULL)
)
COMMENT 'Grano: una fila por categoria en portugues. Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'product_category_name_translation.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/category_translation/',
  format => 'csv',
  header => TRUE,
  schema => 'product_category_name STRING, product_category_name_english STRING'
);
