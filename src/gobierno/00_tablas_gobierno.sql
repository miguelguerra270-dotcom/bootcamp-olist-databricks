-- ============================================================
-- GOBIERNO · 00 · TABLAS DE EVIDENCIA (Nivel 3)
-- Las nueve tablas del "Project Governance as Code". Seis son de
-- evidencia y solo crecen (append); tres se cargan desde los CSV de
-- gobierno/ (source_manifest, processing_config, reference_values)
-- en cargar_marco_gobierno.py.
--
-- Idempotente: CREATE ... IF NOT EXISTS. Nunca CREATE OR REPLACE:
-- reemplazar una tabla de evidencia borraria la evidencia.
-- ${catalogo} lo sustituye src/comun/ejecutar_sql.py
-- ============================================================

USE CATALOG ${catalogo};

CREATE TABLE IF NOT EXISTS gobierno.processing_runs (
  run_id                STRING    COMMENT 'Identificador de la ejecucion del job',
  job                   STRING    COMMENT 'Nombre del job',
  target                STRING    COMMENT 'Entorno del bundle: dev, ci o prod',
  git_sha               STRING    COMMENT 'Commit desplegado',
  ejecutado_por         STRING    COMMENT 'Identidad que ejecuto el job',
  inicio                TIMESTAMP,
  fin                   TIMESTAMP,
  estado                STRING    COMMENT 'EN_CURSO, OK o FALLA',
  filas_bronze          BIGINT,
  filas_silver          BIGINT,
  filas_gold            BIGINT,
  validaciones_fallidas INT,
  detalle               STRING    COMMENT 'Estado de cada tarea en JSON'
)
COMMENT 'Nivel 3 - Evidencia. Grano: una fila por ejecucion del job olist_carga_diaria.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.validation_results (
  run_id        STRING,
  ejecutado_en  TIMESTAMP,
  control       STRING COMMENT 'Nombre del control',
  capa          STRING COMMENT 'bronze, silver, gold, consumo o gobierno',
  objeto        STRING COMMENT 'Tabla o columna evaluada',
  esperado      STRING,
  obtenido      STRING,
  resultado     STRING COMMENT 'OK, AVISO o FALLA',
  politica_id   STRING COMMENT 'Politica de gobierno/politicas.csv que verifica',
  detalle       STRING
)
COMMENT 'Nivel 3 - Evidencia. Grano: una fila por control ejecutado en cada corrida.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.acceptance_checks (
  run_id            STRING,
  evaluado_en       TIMESTAMP,
  kpi               STRING,
  modulo            STRING,
  periodo           STRING,
  cifra_referencia  DECIMAL(18, 2) COMMENT 'Cifra del tablero actual (produccion del cliente)',
  cifra_gold        DECIMAL(18, 2) COMMENT 'Cifra calculada sobre la capa gold',
  diferencia_pct    DECIMAL(9, 4),
  umbral_pct        DECIMAL(9, 4),
  estado            STRING COMMENT 'PROPUESTO_PARA_FIRMA, RECHAZADO o APROBADO',
  validador         STRING COMMENT 'Owner de negocio que debe firmar',
  firmado_por       STRING,
  firmado_en        TIMESTAMP
)
COMMENT 'Nivel 3 - Matriz de homologacion (QA). Grano: una fila por KPI y corrida.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.review_queue (
  sugerencia_id   STRING COMMENT 'md5 de tabla, columna, etiqueta y valor',
  detectado_en    TIMESTAMP,
  origen          STRING COMMENT 'clasificacion_databricks o heuristica_ia',
  tabla           STRING,
  columna         STRING,
  etiqueta        STRING,
  valor_sugerido  STRING,
  confianza       STRING,
  evidencia       STRING COMMENT 'Por que se sugiere; nunca valores reales completos',
  estado          STRING COMMENT 'PENDIENTE o DECIDIDA'
)
COMMENT 'Nivel 3 - Humano en el circuito. Grano: una fila por sugerencia de clasificacion.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.review_decisions (
  sugerencia_id  STRING,
  decidido_en    TIMESTAMP,
  decidido_por   STRING,
  decision       STRING COMMENT 'APROBADA o RECHAZADA',
  valor_final    STRING COMMENT 'Valor de etiqueta que se aplicara',
  motivo         STRING
)
COMMENT 'Nivel 3 - Humano en el circuito. Grano: una fila por decision del steward.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

CREATE TABLE IF NOT EXISTS gobierno.deployment_assets (
  desplegado_en   TIMESTAMP,
  target          STRING,
  git_sha         STRING,
  desplegado_por  STRING,
  recurso_tipo    STRING COMMENT 'jobs, pipelines, dashboards...',
  recurso_clave   STRING COMMENT 'Clave del recurso en el bundle',
  recurso_id      STRING,
  nombre          STRING,
  url             STRING
)
COMMENT 'Nivel 3 - Evidencia de despliegue. Grano: una fila por recurso y despliegue.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);

-- Tabla de derechos para el RLS clasico (04_rls_clasico.sql).
-- NO se carga desde CSV: el acceso se concede con un INSERT del
-- steward y queda auditado en el historial Delta de la tabla.
CREATE TABLE IF NOT EXISTS gobierno.acceso_por_estado (
  usuario     STRING COMMENT 'Email del usuario (current_user())',
  estado      STRING COMMENT 'Estado federativo que puede ver',
  concedido_por STRING,
  concedido_en  TIMESTAMP,
  motivo      STRING
)
COMMENT 'Nivel 2 - Derechos de acceso por estado. Grano: una fila por usuario y estado.'
TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 30 days',
  'delta.logRetentionDuration'         = 'interval 30 days'
);
