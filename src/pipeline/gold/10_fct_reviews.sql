-- ============================================================
-- GOLD · fct_reviews
-- Sin el texto libre: el comentario del cliente se queda en silver.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.fct_reviews (
  CONSTRAINT grano_resena EXPECT (review_id IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por resena (review_id), ya deduplicada.'
TBLPROPERTIES ('capa' = 'gold')
AS
SELECT
  md5(coalesce(CAST(r.review_id AS STRING), '_nulo_'))             AS review_sk,
  md5(coalesce(CAST(p.customer_id AS STRING), '_nulo_'))           AS customer_sk,
  md5(coalesce(CAST(to_date(p.fecha_compra) AS STRING), '_nulo_')) AS date_sk,

  r.review_id,
  r.order_id,
  r.puntuacion,
  r.fecha_resena,
  datediff(DAY, r.fecha_resena, r.fecha_respuesta) AS dias_respuesta,
  r.puntuacion <= 2 AS es_resena_negativa
FROM silver.stg_order_reviews AS r
INNER JOIN silver.int_pedidos_enriquecidos AS p ON r.order_id = p.order_id;
