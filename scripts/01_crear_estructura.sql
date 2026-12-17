-- ============================================================
-- OLIST LAKEHOUSE · 01 · ESTRUCTURA COMPLETA EN UNITY CATALOG
-- Se ejecuta UNA vez, entero ("Run all"), en el editor SQL con el
-- usuario administrador del workspace. Es idempotente: ejecutarlo
-- otra vez no rompe nada y corrige permisos que alguien cambio.
--
-- Requisito previo: los cuatro grupos creados en
--   Settings > Identity and access > Groups
--     olist_ingenieria    construye y opera (Nivel 2)
--     olist_gobierno      especialista y stewards (Nivel 1)
--     olist_analistas     consumidores de gold (Nivel 4)
--     olist_analistas_sp  consumidores regionales (solo Sao Paulo)
--
-- Un catalogo por entorno, los mismos esquemas en cada uno:
--   landing   volumen de archivos (la capa Landing)
--   bronze    copia fiel del origen
--   silver    limpieza, tipos y reglas de negocio
--   gold      modelo estrella certificado
--   consumo   vistas, metric view y tablas de consumo
--   gobierno  marco del Nivel 1 y evidencia del Nivel 3
-- ============================================================

CREATE CATALOG IF NOT EXISTS olist_dev  COMMENT 'Desarrollo: cada estudiante despliega aqui';
CREATE CATALOG IF NOT EXISTS olist_ci   COMMENT 'Integracion continua: lo crea y vacia ci.yml';
CREATE CATALOG IF NOT EXISTS olist_prod COMMENT 'Produccion: solo se escribe desde produccion.yml';

-- ============================================================
-- OLIST_DEV
-- ============================================================
USE CATALOG olist_dev;

CREATE SCHEMA IF NOT EXISTS landing  COMMENT 'Archivos tal como llegan de las fuentes';
CREATE SCHEMA IF NOT EXISTS bronze   COMMENT 'Copia fiel del origen con columnas de auditoria';
CREATE SCHEMA IF NOT EXISTS silver   COMMENT 'Renombrado, tipos y reglas de negocio';
CREATE SCHEMA IF NOT EXISTS gold     COMMENT 'Modelo estrella certificado: 6 dimensiones y 4 hechos';
CREATE SCHEMA IF NOT EXISTS consumo  COMMENT 'Unico punto de conexion para BI, Genie y dashboards';
CREATE SCHEMA IF NOT EXISTS gobierno COMMENT 'Marco de gobierno (Nivel 1) y evidencia (Nivel 3)';

CREATE VOLUME IF NOT EXISTS landing.archivos   COMMENT 'Capa Landing: CSV de Olist, export del CRM y lotes de cambios';
CREATE VOLUME IF NOT EXISTS gobierno.documentos COMMENT 'Diccionario de datos en Excel y documentacion generada';
CREATE VOLUME IF NOT EXISTS landing.documentos  COMMENT 'Gestion documental: contratos, politicas, manuales, plantillas y actas (capitulo extra)';

-- Owners: cada esquema tiene un grupo responsable, no una persona.
ALTER SCHEMA gobierno OWNER TO `olist_gobierno`;

-- RBAC · ingenieria construye en todo el catalogo
GRANT USE CATALOG, CREATE SCHEMA       ON CATALOG olist_dev         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA landing        TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA bronze         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA silver         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA gold           TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA consumo        TO `olist_ingenieria`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, CREATE FUNCTION, EXECUTE, READ VOLUME, WRITE VOLUME
                                       ON SCHEMA gobierno       TO `olist_ingenieria`;

-- RBAC · gobierno lee todo (incluida la PII) y escribe sus decisiones
GRANT USE CATALOG                      ON CATALOG olist_dev         TO `olist_gobierno`;
GRANT USE SCHEMA                       ON SCHEMA landing        TO `olist_gobierno`;
GRANT READ VOLUME, WRITE VOLUME        ON VOLUME landing.documentos TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA bronze         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA silver         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT, MANAGE       ON SCHEMA gold           TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_gobierno`;

-- RBAC · analistas: SOLO gold y consumo. Nunca bronze ni silver (POL-05)
GRANT USE CATALOG                      ON CATALOG olist_dev         TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas`;
GRANT USE CATALOG                      ON CATALOG olist_dev         TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas_sp`;

-- ============================================================
-- OLIST_CI
-- ============================================================
USE CATALOG olist_ci;

CREATE SCHEMA IF NOT EXISTS landing  COMMENT 'Archivos tal como llegan de las fuentes';
CREATE SCHEMA IF NOT EXISTS bronze   COMMENT 'Copia fiel del origen con columnas de auditoria';
CREATE SCHEMA IF NOT EXISTS silver   COMMENT 'Renombrado, tipos y reglas de negocio';
CREATE SCHEMA IF NOT EXISTS gold     COMMENT 'Modelo estrella certificado: 6 dimensiones y 4 hechos';
CREATE SCHEMA IF NOT EXISTS consumo  COMMENT 'Unico punto de conexion para BI, Genie y dashboards';
CREATE SCHEMA IF NOT EXISTS gobierno COMMENT 'Marco de gobierno (Nivel 1) y evidencia (Nivel 3)';

CREATE VOLUME IF NOT EXISTS landing.archivos   COMMENT 'Capa Landing: CSV de Olist, export del CRM y lotes de cambios';
CREATE VOLUME IF NOT EXISTS gobierno.documentos COMMENT 'Diccionario de datos en Excel y documentacion generada';
CREATE VOLUME IF NOT EXISTS landing.documentos  COMMENT 'Gestion documental: contratos, politicas, manuales, plantillas y actas (capitulo extra)';

-- Owners: cada esquema tiene un grupo responsable, no una persona.
ALTER SCHEMA gobierno OWNER TO `olist_gobierno`;

-- RBAC · ingenieria construye en todo el catalogo
GRANT USE CATALOG, CREATE SCHEMA       ON CATALOG olist_ci         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA landing        TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA bronze         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA silver         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA gold           TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA consumo        TO `olist_ingenieria`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, CREATE FUNCTION, EXECUTE, READ VOLUME, WRITE VOLUME
                                       ON SCHEMA gobierno       TO `olist_ingenieria`;

-- RBAC · gobierno lee todo (incluida la PII) y escribe sus decisiones
GRANT USE CATALOG                      ON CATALOG olist_ci         TO `olist_gobierno`;
GRANT USE SCHEMA                       ON SCHEMA landing        TO `olist_gobierno`;
GRANT READ VOLUME, WRITE VOLUME        ON VOLUME landing.documentos TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA bronze         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA silver         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT, MANAGE       ON SCHEMA gold           TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_gobierno`;

-- RBAC · analistas: SOLO gold y consumo. Nunca bronze ni silver (POL-05)
GRANT USE CATALOG                      ON CATALOG olist_ci         TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas`;
GRANT USE CATALOG                      ON CATALOG olist_ci         TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas_sp`;

-- ============================================================
-- OLIST_PROD
-- ============================================================
USE CATALOG olist_prod;

CREATE SCHEMA IF NOT EXISTS landing  COMMENT 'Archivos tal como llegan de las fuentes';
CREATE SCHEMA IF NOT EXISTS bronze   COMMENT 'Copia fiel del origen con columnas de auditoria';
CREATE SCHEMA IF NOT EXISTS silver   COMMENT 'Renombrado, tipos y reglas de negocio';
CREATE SCHEMA IF NOT EXISTS gold     COMMENT 'Modelo estrella certificado: 6 dimensiones y 4 hechos';
CREATE SCHEMA IF NOT EXISTS consumo  COMMENT 'Unico punto de conexion para BI, Genie y dashboards';
CREATE SCHEMA IF NOT EXISTS gobierno COMMENT 'Marco de gobierno (Nivel 1) y evidencia (Nivel 3)';

CREATE VOLUME IF NOT EXISTS landing.archivos   COMMENT 'Capa Landing: CSV de Olist, export del CRM y lotes de cambios';
CREATE VOLUME IF NOT EXISTS gobierno.documentos COMMENT 'Diccionario de datos en Excel y documentacion generada';
CREATE VOLUME IF NOT EXISTS landing.documentos  COMMENT 'Gestion documental: contratos, politicas, manuales, plantillas y actas (capitulo extra)';

-- Owners: cada esquema tiene un grupo responsable, no una persona.
ALTER SCHEMA gobierno OWNER TO `olist_gobierno`;

-- RBAC · ingenieria construye en todo el catalogo
GRANT USE CATALOG, CREATE SCHEMA       ON CATALOG olist_prod         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA landing        TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA bronze         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA silver         TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA gold           TO `olist_ingenieria`;
GRANT ALL PRIVILEGES                   ON SCHEMA consumo        TO `olist_ingenieria`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE, CREATE FUNCTION, EXECUTE, READ VOLUME, WRITE VOLUME
                                       ON SCHEMA gobierno       TO `olist_ingenieria`;

-- RBAC · gobierno lee todo (incluida la PII) y escribe sus decisiones
GRANT USE CATALOG                      ON CATALOG olist_prod         TO `olist_gobierno`;
GRANT USE SCHEMA                       ON SCHEMA landing        TO `olist_gobierno`;
GRANT READ VOLUME, WRITE VOLUME        ON VOLUME landing.documentos TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA bronze         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA silver         TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT, MANAGE       ON SCHEMA gold           TO `olist_gobierno`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_gobierno`;

-- RBAC · analistas: SOLO gold y consumo. Nunca bronze ni silver (POL-05)
GRANT USE CATALOG                      ON CATALOG olist_prod         TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas`;
GRANT USE CATALOG                      ON CATALOG olist_prod         TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA gold           TO `olist_analistas_sp`;
GRANT USE SCHEMA, SELECT               ON SCHEMA consumo        TO `olist_analistas_sp`;

-- ============================================================
-- Comprobacion: debe listar los seis esquemas en cada catalogo
-- ============================================================
SELECT catalog_name, schema_name, schema_owner
FROM system.information_schema.schemata
WHERE catalog_name IN ('olist_dev', 'olist_ci', 'olist_prod')
  AND schema_name <> 'information_schema'
ORDER BY 1, 2;
