# Databricks notebook source
# MAGIC %md
# MAGIC # Matriz de homologacion (QA) contra las cifras oficiales
# MAGIC Toda plataforma nueva debe reproducir las cifras que el negocio ya conoce.
# MAGIC Cada KPI de `gobierno.cifras_referencia` (lo que muestra HOY el tablero que se
# MAGIC va a reemplazar) se recalcula sobre gold y se compara.
# MAGIC
# MAGIC - Diferencia dentro del umbral -> `PROPUESTO_PARA_FIRMA`: la maquina propone,
# MAGIC   el owner de negocio firma (UPDATE con su identidad, ver la guia).
# MAGIC - Fuera del umbral -> `RECHAZADO` y el job termina en rojo.

# COMMAND ----------

from datetime import datetime, timezone
from decimal import Decimal

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("run_id", "manual")
catalogo = dbutils.widgets.get("catalogo")
run_id = dbutils.widgets.get("run_id")
spark.sql(f"USE CATALOG {catalogo}")

VALIDOS = "FROM gold.fct_sales WHERE es_pedido_valido"
CONSULTAS = {
    "ingresos_validos_total":   f"SELECT sum(venta_neta) {VALIDOS}",
    "pedidos_validos":          f"SELECT count(DISTINCT order_id) {VALIDOS}",
    "ticket_medio":             f"SELECT round(sum(venta_neta) / count(DISTINCT order_id), 2) {VALIDOS}",
    "ingresos_validos_2017":    f"SELECT sum(venta_neta) {VALIDOS} AND year(fecha_compra) = 2017",
    "ingresos_validos_2018_08": f"SELECT sum(venta_neta) {VALIDOS} AND date_format(fecha_compra, 'yyyy-MM') = '2018-08'",
    "pagos_total":              "SELECT sum(importe_pago) FROM gold.fct_payments",
    "clientes_unicos":          "SELECT count(*) FROM gold.dim_customer",
    "pedidos_entregados":       "SELECT count(*) FROM gold.fct_delivery",
}

# COMMAND ----------

filas, rechazados = [], []
for ref in spark.table("gobierno.cifras_referencia").collect():
    if ref.kpi not in CONSULTAS:
        raise KeyError(f"KPI sin consulta definida: {ref.kpi}")
    gold = Decimal(str(spark.sql(CONSULTAS[ref.kpi]).first()[0] or 0)).quantize(Decimal("0.01"))
    referencia = Decimal(ref.cifra_referencia)
    umbral = Decimal(ref.umbral_pct)
    diferencia = (abs(gold - referencia) / referencia * 100).quantize(Decimal("0.0001")) if referencia else Decimal(0)
    estado = "PROPUESTO_PARA_FIRMA" if diferencia <= umbral else "RECHAZADO"
    if estado == "RECHAZADO":
        rechazados.append(ref.kpi)
    filas.append((run_id, datetime.now(timezone.utc), ref.kpi, ref.modulo, ref.periodo,
                  referencia, gold, diferencia, umbral, estado, ref.validador, None, None))
    print(f"{estado:<22} {ref.kpi:<26} referencia={referencia:>15} gold={gold:>15} dif={diferencia}%")

esquema = ("run_id string, evaluado_en timestamp, kpi string, modulo string, periodo string, "
           "cifra_referencia decimal(18,2), cifra_gold decimal(18,2), diferencia_pct decimal(9,4), "
           "umbral_pct decimal(9,4), estado string, validador string, firmado_por string, firmado_en timestamp")
spark.createDataFrame(filas, esquema).write.mode("append").saveAsTable("gobierno.acceptance_checks")

if rechazados:
    raise AssertionError(f"KPI fuera de umbral: {rechazados}")
print("Todos los KPI quedan propuestos para la firma del owner de negocio.")
