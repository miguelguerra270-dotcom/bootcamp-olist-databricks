-- ============================================================
-- OLIST LAKEHOUSE · DESPLIEGUE AZUL-VERDE SOBRE LA CAPA DE CONSUMO
--
--   AZUL  = olist_prod.gold   (lo que ven hoy Power BI, Genie, dashboards)
--   VERDE = olist_ci.gold     (construido y validado por ci.yml con el commit candidato)
--
-- Los consumidores solo leen olist_prod.consumo. Conmutar es reemplazar
-- tres vistas: una operacion de metadatos, por debajo del segundo.
--
-- Por que no SHALLOW CLONE, que seria lo mas directo:
-- las tablas protegidas con politicas ABAC no admiten clonacion. Es una
-- limitacion documentada y una buena razon para conmutar vistas.
--
-- Por que funciona con seguridad: olist_ci.gold tiene las MISMAS politicas
-- (el job olist_gobierno corre tambien en ci), y las mascaras se evaluan
-- sobre la tabla base. Atencion: CREATE OR REPLACE VIEW borra etiquetas y
-- politicas adjuntas DIRECTAMENTE a la vista. Por eso las politicas viven en
-- el esquema gold, nunca en las vistas.
-- ============================================================

-- 0. Antes de conmutar: la evidencia de VERDE dice que paso todo
SELECT resultado, count(*) AS controles
FROM olist_ci.gobierno.validation_results
WHERE run_id = (SELECT max_by(run_id, inicio) FROM olist_ci.gobierno.processing_runs)
GROUP BY ALL;                                     -- ninguna FALLA

-- 1. Contraste AZUL contra VERDE: mismas cifras clave
SELECT 'azul' AS lado, round(sum(venta_neta), 2) AS venta, count(*) AS filas FROM olist_prod.gold.fct_sales
UNION ALL
SELECT 'verde', round(sum(venta_neta), 2), count(*) FROM olist_ci.gold.fct_sales;

-- 2. CONMUTAR: consumo de produccion pasa a leer VERDE
CREATE OR REPLACE VIEW olist_prod.consumo.v_ventas AS
SELECT f.order_id, f.numero_item, d.fecha, d.anio, d.anio_mes, d.es_fin_semana, c.categoria,
       cu.segmento, cu.rango_edad, f.estado_cliente, s.estado AS estado_vendedor,
       f.estado_pedido, f.es_pedido_valido, f.venta_neta, f.coste_flete, f.ingreso_total
FROM olist_ci.gold.fct_sales AS f
INNER JOIN olist_ci.gold.dim_date     AS d  ON f.date_sk     = d.date_sk
INNER JOIN olist_ci.gold.dim_category AS c  ON f.category_sk = c.category_sk
INNER JOIN olist_ci.gold.dim_customer AS cu ON f.customer_sk = cu.customer_sk
INNER JOIN olist_ci.gold.dim_seller   AS s  ON f.seller_sk   = s.seller_sk;
-- (anotar el tiempo de ejecucion: es el tiempo de la conmutacion)

-- 3. Comprobar desde el lado del consumidor
SELECT round(sum(venta_neta), 2) FROM olist_prod.consumo.v_ventas;

-- 4. ROLLBACK: volver a AZUL es volver a ejecutar el job de produccion,
--    que recrea las vistas sobre olist_prod.gold (src/consumo/01_vistas_consumo.sql):
--      databricks bundle run olist_carga_diaria -t prod
--    o, inmediato, la misma vista apuntando a olist_prod.gold:
CREATE OR REPLACE VIEW olist_prod.consumo.v_ventas AS
SELECT f.order_id, f.numero_item, d.fecha, d.anio, d.anio_mes, d.es_fin_semana, c.categoria,
       cu.segmento, cu.rango_edad, f.estado_cliente, s.estado AS estado_vendedor,
       f.estado_pedido, f.es_pedido_valido, f.venta_neta, f.coste_flete, f.ingreso_total
FROM olist_prod.gold.fct_sales AS f
INNER JOIN olist_prod.gold.dim_date     AS d  ON f.date_sk     = d.date_sk
INNER JOIN olist_prod.gold.dim_category AS c  ON f.category_sk = c.category_sk
INNER JOIN olist_prod.gold.dim_customer AS cu ON f.customer_sk = cu.customer_sk
INNER JOIN olist_prod.gold.dim_seller   AS s  ON f.seller_sk   = s.seller_sk;
