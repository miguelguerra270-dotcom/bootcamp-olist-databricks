-- ============================================================
-- DOCUMENTAL · 03 · CONSUMO
-- Los analistas ven QUE documentos vigentes existen, nunca su
-- contenido, y solo los publicos e internos. Los contratos y actas
-- (confidenciales) quedan para olist_gobierno en gobierno.*.
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE VIEW consumo.v_documentos_vigentes
COMMENT 'Grano: una fila por documento vigente publico o interno. Sin contenido.'
AS
SELECT
  tipo,
  entidad,
  identificador,
  fecha_documento,
  num_version,
  extension_archivo,
  nombre_archivo,
  owner_negocio
FROM gobierno.catalogo_documental
WHERE estado = 'VIGENTE'
  AND sensibilidad IN ('publico', 'interno');

CREATE OR REPLACE VIEW gobierno.v_resumen_documental
COMMENT 'Grano: una fila por tipo y estado. Tablero del ciclo de vida documental.'
AS
SELECT
  tipo,
  estado,
  count(*) AS documentos,
  sum(tamano_bytes) AS bytes
FROM gobierno.catalogo_documental
GROUP BY ALL;
