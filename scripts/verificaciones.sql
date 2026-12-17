-- ============================================================
-- OLIST LAKEHOUSE · VERIFICACIONES MANUALES POR CAPA
-- Para el editor SQL, despues de cada carga en dev. Ninguna consulta
-- modifica nada. El job hace lo mismo en src/calidad/validaciones.py
-- y deja la evidencia en gobierno.validation_results; aqui se mira a ojo.
-- Cambiar olist_dev por el catalogo que se quiera revisar.
-- ============================================================

USE CATALOG olist_dev;

-- ============================================================
-- BRONZE: recuentos contra el origen publicado
-- ============================================================
SELECT 'orders' AS tabla, count(*) AS filas FROM bronze.orders                      -- 99 441
UNION ALL SELECT 'order_items',          count(*) FROM bronze.order_items           -- 112 650
UNION ALL SELECT 'order_payments',       count(*) FROM bronze.order_payments        -- 103 886
UNION ALL SELECT 'order_reviews',        count(*) FROM bronze.order_reviews         -- 99 224
UNION ALL SELECT 'customers',            count(*) FROM bronze.customers             -- 99 441
UNION ALL SELECT 'products',             count(*) FROM bronze.products              -- 32 951
UNION ALL SELECT 'sellers',              count(*) FROM bronze.sellers               -- 3 095
UNION ALL SELECT 'geolocation',          count(*) FROM bronze.geolocation           -- 1 000 163
UNION ALL SELECT 'category_translation', count(*) FROM bronze.category_translation  -- 71
UNION ALL SELECT 'clientes_crm',         count(*) FROM bronze.clientes_crm          -- 96 096
UNION ALL SELECT 'sellers_cambios',      count(*) FROM bronze.sellers_cambios       -- 3 095 (3 155 tras el lote 02)
ORDER BY filas DESC;

-- Las columnas de auditoria trazan cada fila a su archivo
SELECT _archivo_origen, count(*) AS filas, min(_cargado_en) AS cargado
FROM bronze.order_reviews
GROUP BY ALL;

-- ============================================================
-- SILVER
-- ============================================================

-- La conversion de fechas no perdio datos: CERO compras nulas
SELECT count(*)                         AS filas,
       count_if(fecha_compra IS NULL)   AS compra_nula,
       count_if(fecha_entrega IS NULL)  AS entrega_nula      -- legitimas: no entregados
FROM silver.stg_orders;

-- El renombrado deja a la vista la diferencia entre pedidos y personas
SELECT count(*) AS filas, count(DISTINCT customer_id) AS personas   -- 99 441 / 96 096
FROM silver.stg_customers;

-- Deduplicacion de resenas: ambos iguales, 98 410
SELECT count(*) AS filas, count(DISTINCT review_id) AS resenas
FROM silver.stg_order_reviews;

-- Las expectativas del pipeline: cuantas filas violaron cada regla
-- (tambien visible en la pestana "Data quality" del pipeline)
SELECT
  details:flow_definition.output_dataset::STRING AS tabla,
  explode(from_json(details:flow_progress.data_quality.expectations::STRING,
          'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS e
FROM event_log(TABLE(silver.stg_orders))
WHERE event_type = 'flow_progress'
  AND details:flow_progress.data_quality.expectations IS NOT NULL
ORDER BY timestamp DESC
LIMIT 20;

-- ============================================================
-- GOLD
-- ============================================================
SELECT 'dim_date' AS modelo, count(*) AS filas FROM gold.dim_date   -- 1 096
UNION ALL SELECT 'dim_customer',  count(*) FROM gold.dim_customer    -- 96 096 personas
UNION ALL SELECT 'dim_product',   count(*) FROM gold.dim_product     -- 32 951
UNION ALL SELECT 'dim_category',  count(*) FROM gold.dim_category    -- 74 = 71 + 2 sin traducir + sin_categoria
UNION ALL SELECT 'dim_seller',    count(*) FROM gold.dim_seller      -- 3 095
UNION ALL SELECT 'dim_geography', count(*) FROM gold.dim_geography   -- 19 177
UNION ALL SELECT 'fct_sales',     count(*) FROM gold.fct_sales       -- 112 650
UNION ALL SELECT 'fct_payments',  count(*) FROM gold.fct_payments    -- 103 886
UNION ALL SELECT 'fct_delivery',  count(*) FROM gold.fct_delivery    -- 96 476
UNION ALL SELECT 'fct_reviews',   count(*) FROM gold.fct_reviews     -- 98 410
ORDER BY filas DESC;

-- LA CONSULTA MAS IMPORTANTE DEL PROYECTO: el mismo importe en las tres capas
SELECT
  (SELECT round(sum(CAST(price AS DECIMAL(12, 2))), 2) FROM bronze.order_items)     AS bronze,
  (SELECT round(sum(precio), 2)                        FROM silver.stg_order_items) AS silver,
  (SELECT round(sum(venta_neta), 2)                    FROM gold.fct_sales)         AS gold;
-- Esperado: 13 591 643,70 en las tres

-- La cifra que despues tienen que reproducir Genie y el tablero
SELECT
  round(sum(venta_neta), 2)                            AS ingresos_validos,   -- 13 494 400,74
  count(DISTINCT order_id)                             AS pedidos_validos,    -- 98 199
  round(sum(venta_neta) / count(DISTINCT order_id), 2) AS ticket_medio        -- 137,42
FROM gold.fct_sales
WHERE es_pedido_valido;

-- ============================================================
-- GOBIERNO: la evidencia de la ultima ejecucion
-- ============================================================
SELECT * FROM gobierno.processing_runs ORDER BY inicio DESC LIMIT 5;

SELECT resultado, count(*) AS controles
FROM gobierno.validation_results
WHERE run_id = (SELECT max_by(run_id, inicio) FROM gobierno.processing_runs)
GROUP BY ALL;

SELECT kpi, cifra_referencia, cifra_gold, diferencia_pct, estado
FROM gobierno.acceptance_checks
WHERE run_id = (SELECT max_by(run_id, inicio) FROM gobierno.processing_runs);
