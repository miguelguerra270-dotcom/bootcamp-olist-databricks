-- ============================================================
-- CONSUMO · 01 · VISTAS DE CONSUMO (Nivel 4)
-- El unico punto de conexion para Power BI, dashboards y Genie.
-- Las politicas ABAC de gold siguen actuando a traves de la vista:
-- un analista que consulta consumo.v_clientes ve el email enmascarado.
--
-- Tambien es el interruptor del despliegue azul-verde
-- (scripts/azul_verde.sql): conmutar es reemplazar estas vistas.
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE VIEW consumo.v_ventas
COMMENT 'Grano: una fila por item de pedido, con los atributos de fecha, categoria, cliente y vendedor ya unidos.'
AS
SELECT
  f.order_id,
  f.numero_item,
  d.fecha,
  d.anio,
  d.anio_mes,
  d.es_fin_semana,
  c.categoria,
  cu.segmento,
  cu.rango_edad,
  f.estado_cliente,
  s.estado AS estado_vendedor,
  f.estado_pedido,
  f.es_pedido_valido,
  f.venta_neta,
  f.coste_flete,
  f.ingreso_total
FROM gold.fct_sales AS f
INNER JOIN gold.dim_date     AS d  ON f.date_sk     = d.date_sk
INNER JOIN gold.dim_category AS c  ON f.category_sk = c.category_sk
INNER JOIN gold.dim_customer AS cu ON f.customer_sk = cu.customer_sk
INNER JOIN gold.dim_seller   AS s  ON f.seller_sk   = s.seller_sk;

CREATE OR REPLACE VIEW consumo.v_clientes
COMMENT 'Grano: una fila por persona. Nombre, email y telefono llegan enmascarados para analistas (ABAC en gold).'
AS
SELECT
  customer_id,
  nombre_completo,
  email,
  telefono,
  ciudad,
  estado,
  segmento,
  rango_edad,
  consentimiento_marketing
FROM gold.dim_customer;

CREATE OR REPLACE VIEW consumo.v_entregas
COMMENT 'Grano: una fila por pedido entregado.'
AS
SELECT
  f.order_id,
  d.anio_mes      AS anio_mes_compra,
  g.estado        AS estado_destino,
  f.dias_entrega,
  f.dias_desviacion,
  f.entrega_con_retraso
FROM gold.fct_delivery AS f
INNER JOIN gold.dim_date      AS d ON f.date_sk      = d.date_sk
INNER JOIN gold.dim_geography AS g ON f.geography_sk = g.geography_sk;
