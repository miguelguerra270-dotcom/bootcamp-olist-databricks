-- ============================================================
-- BRONZE · geolocation
-- Origen: Olist / Kaggle · archivo olist_geolocation_dataset.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.geolocation (
  CONSTRAINT clave_presente EXPECT (geolocation_zip_code_prefix IS NOT NULL)
)
COMMENT 'Grano: una fila por coordenada; un prefijo postal tiene muchas. Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'olist_geolocation_dataset.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/olist/geolocation/',
  format => 'csv',
  header => TRUE,
  schema => 'geolocation_zip_code_prefix STRING, geolocation_lat STRING, geolocation_lng STRING, geolocation_city STRING, geolocation_state STRING'
);
