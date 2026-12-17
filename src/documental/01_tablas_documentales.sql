-- ============================================================
-- DOCUMENTAL · 01 · ESTRUCTURA (DAMA: gestion documental y de contenidos)
-- El volumen landing.documentos guarda los ARCHIVOS. Estas tablas
-- guardan lo que se sabe de ellos: que son, de quien, que tan
-- sensibles, cuanto tiempo se conservan y que dicen.
-- La configuracion (tipos, formatos, retencion) esta en
-- gobierno/tipos_documentales.csv, cargada por el job olist_gobierno.
-- ============================================================

USE CATALOG ${catalogo};

CREATE TABLE IF NOT EXISTS gobierno.catalogo_documental (
  ruta               STRING    COMMENT 'Ruta completa del archivo en el volumen',
  nombre_archivo     STRING,
  tipo               STRING    COMMENT 'contrato, politica, manual, plantilla, acta',
  entidad            STRING    COMMENT 'A que se refiere: vendedor, olist, gobierno...',
  identificador      STRING    COMMENT 'Identificador dentro de la entidad',
  fecha_documento    DATE,
  num_version            INT,
  extension_archivo          STRING,
  tamano_bytes       BIGINT,
  sha256             STRING    COMMENT 'Huella del contenido: integridad y duplicados',
  modificado_en      TIMESTAMP,
  cumple_convencion  BOOLEAN,
  sensibilidad       STRING,
  owner_negocio      STRING,
  steward            STRING,
  fecha_expurgo      DATE      COMMENT 'fecha_documento + retencion del tipo',
  estado             STRING    COMMENT 'VIGENTE, REEMPLAZADO, DUPLICADO, EXPURGAR, RECHAZADO o RETIRADO',
  motivo             STRING,
  registrado_en      TIMESTAMP,
  actualizado_en     TIMESTAMP
)
COMMENT 'Documental. Grano: una fila por archivo (ruta) del volumen landing.documentos.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.contenido_documental (
  sha256        STRING  COMMENT 'Mismo contenido, misma fila: se extrae una sola vez',
  ruta          STRING,
  texto         STRING  COMMENT 'Texto extraido del documento',
  n_caracteres  INT,
  contiene_pii  BOOLEAN COMMENT 'El texto contiene emails o telefonos',
  metodo        STRING  COMMENT 'pypdf, python-docx, texto o ai_parse_document',
  extraido_en   TIMESTAMP
)
COMMENT 'Documental. Grano: una fila por contenido distinto (sha256).';

-- El volumen es confidencial: contiene contratos con datos de representantes
ALTER VOLUME landing.documentos SET TAGS ('sensibilidad' = 'confidencial', 'dominio' = 'comercial');
