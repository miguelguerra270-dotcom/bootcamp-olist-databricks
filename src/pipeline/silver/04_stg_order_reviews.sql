-- ============================================================
-- SILVER · stg_order_reviews
-- Deduplica: el origen repite algunos review_id.
-- Conserva el comentario libre: puede contener datos personales y
-- por eso el contrato lo marca pii = texto_libre. NO pasa a gold.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW silver.stg_order_reviews (
  CONSTRAINT puntuacion_valida EXPECT (puntuacion BETWEEN 1 AND 5)
)
COMMENT 'Grano: una fila por resena (review_id), ya deduplicada. Incluye texto libre del cliente.'
TBLPROPERTIES ('capa' = 'silver')
AS
WITH origen AS (
  SELECT * FROM bronze.order_reviews
),

renombrado AS (
  SELECT
    review_id,
    order_id,
    CAST(review_score AS INT) AS puntuacion,

    nullif(trim(review_comment_title), '')   AS titulo_comentario,
    nullif(trim(review_comment_message), '') AS comentario,

    try_to_timestamp(review_creation_date)    AS fecha_resena,
    try_to_timestamp(review_answer_timestamp) AS fecha_respuesta,

    _archivo_origen AS archivo_origen,
    _cargado_en     AS cargado_en
  FROM origen
)

SELECT *
FROM renombrado
-- Se conserva la version mas reciente de cada resena: sin esto,
-- review_sk no seria unica en gold.fct_reviews.
QUALIFY row_number() OVER (
  PARTITION BY review_id
  ORDER BY fecha_respuesta DESC NULLS LAST, fecha_resena DESC NULLS LAST
) = 1;
