-- ============================================================
-- BRONZE · clientes_crm
-- Origen: CRM exportado a carpeta compartida (sintetico) · archivo clientes_crm.csv
-- Copia fiel: todas las columnas como STRING. Los tipos se
-- resuelven en silver; aqui nada se transforma, se TRAZA.
--
-- GENERADO por scripts/dab.py desde dab/fuentes.yml.
-- No editar a mano: cambiar la definicion y regenerar.
-- ============================================================

CREATE OR REFRESH STREAMING TABLE bronze.clientes_crm (
  CONSTRAINT clave_presente EXPECT (customer_unique_id IS NOT NULL)
)
COMMENT 'Grano: una fila por persona del CRM (customer_unique_id). Contiene PII. Copia fiel del archivo de origen con columnas de auditoria.'
TBLPROPERTIES (
  'capa' = 'bronze',
  'origen' = 'clientes_crm.csv'
)
AS SELECT
  *,
  _metadata.file_path              AS _archivo_origen,
  _metadata.file_modification_time AS _archivo_modificado_en,
  current_timestamp()              AS _cargado_en
FROM STREAM read_files(
  '${landing}/crm/clientes/',
  format => 'csv',
  header => TRUE,
  sep => ';',
  schema => 'customer_unique_id STRING, nombre_completo STRING, email STRING, telefono STRING, direccion STRING, fecha_nacimiento STRING, segmento STRING, consentimiento_marketing STRING, fecha_alta_crm STRING'
);
