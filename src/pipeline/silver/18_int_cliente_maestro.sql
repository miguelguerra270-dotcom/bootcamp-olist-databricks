-- ============================================================
-- SILVER · int_cliente_maestro  (datos maestros · DAMA)
-- El REGISTRO MAESTRO del cliente: una sola version de cada persona
-- a partir de dos fuentes que no coinciden (Olist y el CRM).
--
-- Reglas de supervivencia (que valor sobrevive cuando las fuentes
-- discrepan), declaradas y trazables:
--   R1 Identidad  : customer_id (= customer_unique_id) es la clave maestra.
--   R2 Contacto   : nombre, email y telefono salen del CRM, el sistema
--                   de registro de los datos de contacto.
--   R3 Ubicacion  : gana la direccion del pedido MAS RECIENTE de Olist
--                   (dato mas fresco); si la persona no tiene pedidos,
--                   la del CRM.
--   R4 Linaje     : cada fila dice que regla aplico y si las fuentes
--                   discrepaban (conflicto_estado).
--
-- gold.dim_customer usa max() por persona: elige un valor sin regla de
-- negocio. Contrastarlo con esta tabla es el ejercicio de la Seccion 07.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.int_cliente_maestro
COMMENT 'Grano: una fila por persona (customer_id). Registro maestro con reglas de supervivencia R1-R4.'
TBLPROPERTIES ('capa' = 'silver', 'dominio_maestro' = 'cliente')
AS
WITH pedidos_cliente AS (
  SELECT
    c.customer_id,
    c.codigo_postal,
    c.ciudad,
    c.estado,
    o.fecha_compra,
    o.order_id
  FROM silver.stg_customers AS c
  INNER JOIN silver.stg_orders AS o ON c.customer_pedido_id = o.customer_pedido_id
),

-- R3: el pedido mas reciente de cada persona (empate: el order_id mayor)
ubicacion_reciente AS (
  SELECT
    customer_id,
    codigo_postal,
    ciudad,
    estado,
    fecha_compra AS fecha_ultimo_pedido
  FROM (
    SELECT
      *,
      row_number() OVER (PARTITION BY customer_id ORDER BY fecha_compra DESC, order_id DESC) AS orden
    FROM pedidos_cliente
  )
  WHERE orden = 1
),

historial AS (
  SELECT
    customer_id,
    count(*)               AS n_pedidos,
    count(DISTINCT estado) AS n_estados_distintos
  FROM pedidos_cliente
  GROUP BY customer_id
),

crm AS (
  SELECT
    customer_id,
    nombre_completo,
    email,
    telefono,
    -- La direccion del CRM termina en "Ciudad/UF - CEP 00000-000"
    nullif(regexp_extract(direccion, '/([A-Z]{2}) - CEP', 1), '') AS estado_crm
  FROM silver.stg_clientes_crm
),

personas AS (
  SELECT customer_id FROM historial
  UNION DISTINCT
  SELECT customer_id FROM crm
)

SELECT
  p.customer_id,

  -- R2: contacto desde el CRM
  k.nombre_completo,
  k.email,
  k.telefono,

  -- R3: ubicacion del pedido mas reciente; si no hay pedidos, la del CRM
  u.codigo_postal,
  u.ciudad,
  coalesce(u.estado, k.estado_crm) AS estado,
  CASE
    WHEN u.estado IS NOT NULL THEN 'R3_pedido_mas_reciente'
    WHEN k.estado_crm IS NOT NULL THEN 'R3_crm_sin_pedidos'
    ELSE 'sin_ubicacion'
  END AS regla_ubicacion,

  -- R4: trazabilidad y conflictos entre fuentes
  k.estado_crm,
  u.estado IS NOT NULL AND k.estado_crm IS NOT NULL AND u.estado <> k.estado_crm AS conflicto_estado,
  coalesce(h.n_pedidos, 0)            AS n_pedidos,
  coalesce(h.n_estados_distintos, 0)  AS n_estados_distintos,
  u.fecha_ultimo_pedido,
  k.customer_id IS NOT NULL           AS en_crm,
  h.customer_id IS NOT NULL           AS en_olist
FROM personas AS p
LEFT JOIN historial          AS h ON p.customer_id = h.customer_id
LEFT JOIN ubicacion_reciente AS u ON p.customer_id = u.customer_id
LEFT JOIN crm                AS k ON p.customer_id = k.customer_id;
