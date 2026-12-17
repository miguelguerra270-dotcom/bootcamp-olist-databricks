-- ============================================================
-- CONSUMO · 02 · METRIC VIEW (Nivel 4)
-- La capa semantica gobernada: el "ticket medio" se define UNA vez
-- aqui y Genie, los dashboards y cualquier SQL lo calculan igual.
-- Sin ella, cada tablero redefine la formula y las cifras divergen.
--
--   SELECT `Mes`, MEASURE(`Venta neta valida`), MEASURE(`Ticket medio`)
--   FROM consumo.metricas_ventas
--   GROUP BY ALL ORDER BY 1;
-- ============================================================

USE CATALOG ${catalogo};

CREATE OR REPLACE VIEW consumo.metricas_ventas
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Grano de origen: item de pedido (gold.fct_sales). Las medidas validas excluyen pedidos cancelados e indisponibles."
source: ${catalogo}.gold.fct_sales

joins:
  - name: fecha
    source: ${catalogo}.gold.dim_date
    'on': source.date_sk = fecha.date_sk
  - name: categoria
    source: ${catalogo}.gold.dim_category
    'on': source.category_sk = categoria.category_sk
  - name: cliente
    source: ${catalogo}.gold.dim_customer
    'on': source.customer_sk = cliente.customer_sk

dimensions:
  - name: Mes
    expr: fecha.anio_mes
  - name: Anio
    expr: fecha.anio
  - name: Categoria
    expr: categoria.categoria
  - name: Estado del cliente
    expr: source.estado_cliente
  - name: Segmento
    expr: cliente.segmento
  - name: Estado del pedido
    expr: source.estado_pedido

measures:
  - name: Venta neta valida
    expr: SUM(source.venta_neta) FILTER (WHERE source.es_pedido_valido)
  - name: Pedidos validos
    expr: COUNT(DISTINCT source.order_id) FILTER (WHERE source.es_pedido_valido)
  - name: Ticket medio
    expr: SUM(source.venta_neta) FILTER (WHERE source.es_pedido_valido) / COUNT(DISTINCT source.order_id) FILTER (WHERE source.es_pedido_valido)
  - name: Coste de flete
    expr: SUM(source.coste_flete)
  - name: Venta bruta (todos los estados)
    expr: SUM(source.venta_neta)
$$;
