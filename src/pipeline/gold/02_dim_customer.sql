-- ============================================================
-- GOLD · dim_customer
-- Grano: la PERSONA, no el pedido. Se enriquece con el CRM, pero
-- solo con lo minimo necesario para el analisis: nombre, email y
-- telefono (enmascarados por ABAC para analistas), segmento y un
-- rango de edad ya calculado en silver. Direccion y fecha de
-- nacimiento no se leen aqui: se quedan en silver (POL-03).
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.dim_customer (
  CONSTRAINT clave_presente EXPECT (customer_sk IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por persona (customer_id). Contiene PII protegida por politicas ABAC.'
TBLPROPERTIES ('capa' = 'gold')
AS
WITH clientes AS (
  SELECT
    customer_id,
    max(codigo_postal) AS codigo_postal,
    max(ciudad)        AS ciudad,
    max(estado)        AS estado,
    count(*)           AS n_registros_pedido
  FROM silver.stg_customers
  GROUP BY customer_id
),

crm AS (
  SELECT
    customer_id,
    nombre_completo,
    email,
    telefono,
    segmento,
    consentimiento_marketing,
    rango_edad
  FROM silver.stg_clientes_crm
)

SELECT
  md5(coalesce(CAST(c.customer_id AS STRING), '_nulo_')) AS customer_sk,

  c.customer_id,
  c.codigo_postal,
  c.ciudad,
  c.estado,
  c.n_registros_pedido,

  coalesce(k.nombre_completo, 'sin_crm') AS nombre_completo,
  k.email,
  k.telefono,
  coalesce(k.segmento, 'sin_crm')        AS segmento,
  coalesce(k.consentimiento_marketing, FALSE) AS consentimiento_marketing,
  coalesce(k.rango_edad, 'desconocido')  AS rango_edad
FROM clientes AS c
LEFT JOIN crm AS k ON c.customer_id = k.customer_id;
