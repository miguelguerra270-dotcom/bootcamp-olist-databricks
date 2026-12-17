-- ============================================================
-- GOLD · fct_sales
-- La tabla que sostiene los tableros. Incremental sin escribir
-- nada: el motor serverless refresca la vista materializada de
-- forma incremental cuando puede demostrar que es equivalente.
-- ============================================================

CREATE OR REFRESH MATERIALIZED VIEW gold.fct_sales (
  CONSTRAINT grano_item EXPECT (order_id IS NOT NULL AND numero_item IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT 'Grano: una fila por item de pedido (order_id + numero_item). Medidas aditivas.'
TBLPROPERTIES ('capa' = 'gold')
AS
WITH items   AS (SELECT * FROM silver.int_items_enriquecidos),
     pedidos AS (SELECT * FROM silver.int_pedidos_enriquecidos)

SELECT
  md5(concat_ws('|', i.order_id, CAST(i.numero_item AS STRING))) AS sales_sk,

  -- Claves foraneas: el hash se calcula sobre el CONTENIDO
  md5(coalesce(CAST(p.customer_id AS STRING), '_nulo_'))            AS customer_sk,
  md5(coalesce(CAST(i.product_id AS STRING), '_nulo_'))             AS product_sk,
  md5(coalesce(CAST(i.categoria AS STRING), '_nulo_'))              AS category_sk,
  md5(coalesce(CAST(i.seller_id AS STRING), '_nulo_'))              AS seller_sk,
  md5(coalesce(CAST(to_date(p.fecha_compra) AS STRING), '_nulo_'))  AS date_sk,

  -- Dimension degenerada
  i.order_id,
  i.numero_item,

  -- Medidas, todas aditivas. Ningun porcentaje ni media.
  i.precio        AS venta_neta,
  i.flete         AS coste_flete,
  i.importe_total AS ingreso_total,

  -- Atributos de contexto. es_pedido_valido viaja como atributo, no
  -- como filtro. estado_cliente habilita la seguridad por filas.
  p.estado_pedido,
  p.es_pedido_valido,
  p.estado_cliente,
  p.fecha_compra

-- INNER JOIN: un item sin pedido es un dato corrupto
FROM items AS i
INNER JOIN pedidos AS p ON i.order_id = p.order_id;
