-- ============================================================
-- SILVER · stg_customers
-- El renombrado que corrige el origen: lo que Olist llama
-- customer_id identifica el PEDIDO; customer_unique_id, a la PERSONA.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_customers
COMMENT 'Grano: una fila por cliente-pedido (customer_pedido_id). customer_id identifica a la PERSONA.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.customers
)
SELECT
  customer_id        AS customer_pedido_id,
  customer_unique_id AS customer_id,

  customer_zip_code_prefix     AS codigo_postal,
  initcap(trim(customer_city)) AS ciudad,
  upper(trim(customer_state))  AS estado,

  _archivo_origen AS archivo_origen,
  _cargado_en     AS cargado_en
FROM origen;
