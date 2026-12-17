-- ============================================================
-- DOCUMENTAL · 02 · REGISTRAR Y CLASIFICAR (POL-15)
-- Lee todos los archivos del volumen, calcula su huella sha256, valida
-- la convencion de nombres, cruza con los tipos documentales y decide
-- su estado. Precedencia de estados:
--
--   RECHAZADO  no cumple la convencion, tipo desconocido o formato no admitido
--   DUPLICADO  mismo contenido (sha256) que otro archivo ya registrado
--   EXPURGAR   su fecha de expurgo ya paso
--   REEMPLAZADO existe una version mayor del mismo documento
--   VIGENTE    todo lo demas
--   RETIRADO   estaba registrado y ya no esta en el volumen
--
-- Convencion: <tipo>__<entidad>-<identificador>__<aaaammdd>__v<nn>.<ext>
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE TEMPORARY VIEW documentos_clasificados AS
WITH archivos AS (
  SELECT
    path                                     AS ruta,
    regexp_extract(path, '([^/]+)$', 1)      AS nombre_archivo,
    length                                   AS tamano_bytes,
    modificationTime                         AS modificado_en,
    sha2(content, 256)                       AS sha256
  FROM read_files(
    '/Volumes/${catalogo}/landing/documentos/',
    format => 'binaryFile',
    recursiveFileLookup => TRUE
  )
),

partes AS (
  SELECT
    *,
    nombre_archivo RLIKE '^[a-z]+__[a-z0-9]+-[a-z0-9-]+__[0-9]{8}__v[0-9]{2}\\.[a-z0-9]+$' AS cumple_convencion,
    nullif(regexp_extract(nombre_archivo, '^([a-z]+)__', 1), '')                                    AS tipo,
    nullif(regexp_extract(nombre_archivo, '^[a-z]+__([a-z0-9]+)-', 1), '')                          AS entidad,
    nullif(regexp_extract(nombre_archivo, '^[a-z]+__[a-z0-9]+-([a-z0-9-]+)__', 1), '')              AS identificador,
    CAST(try_to_timestamp(regexp_extract(nombre_archivo, '__([0-9]{8})__', 1), 'yyyyMMdd') AS DATE) AS fecha_documento,
    try_cast(regexp_extract(nombre_archivo, '__v([0-9]{2})\\.', 1) AS INT)              AS num_version,
    lower(regexp_extract(nombre_archivo, '\\.([A-Za-z0-9]+)$', 1))                      AS extension_archivo
  FROM archivos
),

con_tipo AS (
  SELECT
    p.*,
    t.tipo IS NOT NULL                                                    AS tipo_conocido,
    array_contains(split(t.formatos_admitidos, '\\|'), p.extension_archivo)       AS formato_admitido,
    t.sensibilidad,
    t.owner_negocio,
    t.steward,
    add_months(p.fecha_documento, 12 * CAST(t.retencion_anios AS INT))     AS fecha_expurgo,
    max(p.num_version) OVER (PARTITION BY p.tipo, p.entidad, p.identificador) AS version_maxima
  FROM partes AS p
  LEFT JOIN gobierno.tipos_documentales AS t ON p.tipo = t.tipo
),

-- Entre archivos con el mismo contenido, el original es el valido mas
-- antiguo: una copia mal nombrada nunca desplaza al documento correcto
con_orden AS (
  SELECT
    *,
    row_number() OVER (
      PARTITION BY sha256
      ORDER BY
        CASE WHEN cumple_convencion AND tipo_conocido AND coalesce(formato_admitido, FALSE) THEN 0 ELSE 1 END,
        fecha_documento,
        ruta
    ) AS orden_contenido
  FROM con_tipo
)

SELECT
  ruta,
  nombre_archivo,
  tipo,
  entidad,
  identificador,
  fecha_documento,
  num_version,
  extension_archivo,
  tamano_bytes,
  sha256,
  modificado_en,
  cumple_convencion,
  coalesce(sensibilidad, 'confidencial') AS sensibilidad,
  owner_negocio,
  steward,
  fecha_expurgo,
  CASE
    WHEN NOT cumple_convencion OR NOT tipo_conocido OR NOT coalesce(formato_admitido, FALSE) THEN 'RECHAZADO'
    WHEN orden_contenido > 1            THEN 'DUPLICADO'
    WHEN fecha_expurgo < current_date() THEN 'EXPURGAR'
    WHEN num_version < version_maxima   THEN 'REEMPLAZADO'
    ELSE 'VIGENTE'
  END AS estado,
  CASE
    WHEN NOT cumple_convencion THEN 'El nombre no cumple <tipo>__<entidad>-<id>__<aaaammdd>__v<nn>.<ext>'
    WHEN NOT tipo_conocido THEN concat('Tipo documental desconocido: ', tipo)
    WHEN NOT coalesce(formato_admitido, FALSE) THEN concat('Formato ', extension_archivo, ' no admitido para ', tipo)
    WHEN orden_contenido > 1 THEN 'Mismo sha256 que otro archivo registrado'
    WHEN fecha_expurgo < current_date() THEN concat('Retencion vencida el ', CAST(fecha_expurgo AS STRING))
    WHEN num_version < version_maxima THEN concat('Superado por la version ', CAST(version_maxima AS STRING))
  END AS motivo
FROM con_orden;

-- Sentencia final: alta de lo nuevo, actualizacion de lo conocido y
-- RETIRADO para lo que ya no esta en el volumen. Nada se borra del
-- catalogo: el historial Delta guarda cada cambio de estado.
MERGE INTO gobierno.catalogo_documental AS c
USING documentos_clasificados AS d
  ON c.ruta = d.ruta
WHEN MATCHED THEN UPDATE SET
  c.tamano_bytes = d.tamano_bytes, c.sha256 = d.sha256, c.modificado_en = d.modificado_en,
  c.sensibilidad = d.sensibilidad, c.owner_negocio = d.owner_negocio, c.steward = d.steward,
  c.fecha_expurgo = d.fecha_expurgo, c.estado = d.estado, c.motivo = d.motivo,
  c.actualizado_en = current_timestamp()
WHEN NOT MATCHED THEN INSERT (
  ruta, nombre_archivo, tipo, entidad, identificador, fecha_documento, num_version, extension_archivo,
  tamano_bytes, sha256, modificado_en, cumple_convencion, sensibilidad, owner_negocio, steward,
  fecha_expurgo, estado, motivo, registrado_en, actualizado_en
) VALUES (
  d.ruta, d.nombre_archivo, d.tipo, d.entidad, d.identificador, d.fecha_documento, d.num_version, d.extension_archivo,
  d.tamano_bytes, d.sha256, d.modificado_en, d.cumple_convencion, d.sensibilidad, d.owner_negocio, d.steward,
  d.fecha_expurgo, d.estado, d.motivo, current_timestamp(), current_timestamp()
)
WHEN NOT MATCHED BY SOURCE AND c.estado <> 'RETIRADO' THEN UPDATE SET -- noqa: RF04
  c.estado = 'RETIRADO', c.motivo = 'Ya no esta en el volumen', c.actualizado_en = current_timestamp();
