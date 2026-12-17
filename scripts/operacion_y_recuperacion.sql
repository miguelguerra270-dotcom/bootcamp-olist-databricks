-- ============================================================
-- OLIST LAKEHOUSE · OPERACION Y RECUPERACION
-- Que se puede recuperar, con que, y que NO.
-- ============================================================

USE CATALOG olist_dev;

-- ============================================================
-- 1. TIME TRAVEL sobre tablas Delta gestionadas (gobierno, consumo)
-- ============================================================
DESCRIBE HISTORY gobierno.review_decisions;

-- Ver la tabla como estaba hace una hora
SELECT * FROM gobierno.review_decisions TIMESTAMP AS OF current_timestamp() - INTERVAL 1 HOUR;

-- Un DELETE por error...
DELETE FROM gobierno.review_decisions WHERE decision = 'APROBADA';
-- ...se deshace volviendo a la version anterior
-- (sustituir 3 por la version previa al DELETE que muestra DESCRIBE HISTORY)
RESTORE TABLE gobierno.review_decisions TO VERSION AS OF 3;

-- ============================================================
-- 2. UNDROP: una tabla gestionada borrada se recupera durante 7 dias
-- ============================================================
DROP TABLE consumo.clientes_contacto;
SHOW TABLES DROPPED IN consumo;
UNDROP TABLE consumo.clientes_contacto;

-- ============================================================
-- 3. Tablas del pipeline (bronze, silver, gold): NO se restauran a mano.
--    Se reconstruyen: el codigo esta en git y bronze es la copia fiel.
--      databricks bundle run olist_medallion -t dev --full-refresh-all
--    EXCEPTO las que llevan 'pipelines.reset.allowed' = 'false'
--    (bronze.sellers_cambios y silver.sellers_historia): el refresco
--    completo las respeta. Su historia es lo unico irrecuperable.
-- ============================================================
SHOW TBLPROPERTIES silver.sellers_historia ('pipelines.reset.allowed');

-- ============================================================
-- 4. Rollback de CODIGO: se despliega el commit anterior
--      git checkout v1.4.0
--      databricks bundle deploy -t prod
--      databricks bundle run olist_carga_diaria -t prod
--    deployment_assets dice que commit habia en cada momento:
-- ============================================================
SELECT desplegado_en, git_sha, recurso_clave, nombre
FROM gobierno.deployment_assets
ORDER BY desplegado_en DESC;

-- ============================================================
-- 5. Coste: lo que consumio el proyecto (tablas de sistema de facturacion)
-- ============================================================
SELECT usage_date, sku_name, round(sum(usage_quantity), 2) AS dbu
FROM system.billing.usage
WHERE usage_date >= current_date() - INTERVAL 7 DAYS
GROUP BY ALL
ORDER BY usage_date DESC, dbu DESC;
