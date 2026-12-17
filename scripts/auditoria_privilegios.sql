-- ============================================================
-- OLIST LAKEHOUSE · AUDITORIA DE PRIVILEGIOS, LINAJE Y ACCESOS
-- Mensual, responsable: olist_gobierno (ver gobierno/raci.csv).
-- La primera consulta DEBE devolver cero filas (POL-05).
-- ============================================================

-- 1. Ningun consumidor con acceso a bronze, silver o landing: CERO filas
SELECT table_catalog, table_schema, table_name, grantee, privilege_type
FROM system.information_schema.table_privileges
WHERE table_catalog IN ('olist_dev', 'olist_ci', 'olist_prod')
  AND table_schema IN ('bronze', 'silver', 'landing')
  AND grantee IN ('olist_analistas', 'olist_analistas_sp')
UNION ALL
SELECT catalog_name, schema_name, NULL, grantee, privilege_type
FROM system.information_schema.schema_privileges
WHERE catalog_name IN ('olist_dev', 'olist_ci', 'olist_prod')
  AND schema_name IN ('bronze', 'silver', 'landing')
  AND grantee IN ('olist_analistas', 'olist_analistas_sp');

-- 2. Ningun privilegio concedido a una PERSONA en produccion: solo a grupos.
--    Un permiso personal sobrevive a la salida de la persona del proyecto.
SELECT schema_name, grantee, privilege_type
FROM system.information_schema.schema_privileges
WHERE catalog_name = 'olist_prod'
  AND grantee LIKE '%@%';

-- 3. Mapa de clasificacion: que columnas tienen datos personales y donde
SELECT schema_name, table_name, column_name, tag_value AS pii
FROM olist_prod.information_schema.column_tags
WHERE tag_name = 'pii'
ORDER BY 1, 2, 3;

-- 4. Activos certificados
SELECT schema_name, table_name, tag_value
FROM olist_prod.information_schema.table_tags
WHERE tag_name = 'system.certification_status';

-- 5. Linaje de extremo a extremo: de que se alimenta gold.fct_sales
--    (tablas de sistema; si el workspace no las expone, usar la
--    pestana Lineage del Catalog Explorer)
SELECT DISTINCT source_table_full_name, target_table_full_name, entity_type
FROM system.access.table_lineage
WHERE target_table_full_name LIKE 'olist_prod.%'
  AND event_date >= current_date() - INTERVAL 30 DAYS
ORDER BY target_table_full_name;

-- 6. Quien consulto datos personales en los ultimos 7 dias
SELECT event_time, user_identity.email AS usuario, action_name,
       request_params.full_name_arg AS objeto
FROM system.access.audit
WHERE service_name = 'unityCatalog'
  AND request_params.full_name_arg IN ('olist_prod.gold.dim_customer', 'olist_prod.silver.stg_clientes_crm')
  AND event_date >= current_date() - INTERVAL 7 DAYS
ORDER BY event_time DESC
LIMIT 100;

-- 7. Cambios del marco de gobierno: cada carga del job es una version
DESCRIBE HISTORY olist_prod.gobierno.politicas;

-- 8. Quien concedio acceso por estado y cuando (RLS clasico)
DESCRIBE HISTORY olist_prod.gobierno.acceso_por_estado;
