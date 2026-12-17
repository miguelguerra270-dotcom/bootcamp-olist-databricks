-- ============================================================
-- BRONZE · sellers_cambios
-- Origen: lotes de cambios de vendedores (simulacion) · archivo sellers_cambios_lote_*.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.sellers_cambios (
  CONSTRAINT clave_presente EXPECT (seller_id IS NOT NULL AND actualizado_en IS NOT NULL)
)
COMMENT 'Grano: una fila por version de vendedor recibida (alimenta el SCD tipo 2). Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'sellers_cambios_lote_*.csv',
  'pipelines.reset.allowed' = 'false'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/simulacion/sellers_cambios/',
  format => 'csv',
  header => TRUE,
  schema => 'seller_id STRING, seller_zip_code_prefix STRING, seller_city STRING, seller_state STRING, actualizado_en STRING'
);
