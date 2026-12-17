# Databricks notebook source
# MAGIC %md
# MAGIC # Aplicar el contrato de gobierno (Governance as Code)
# MAGIC Despues de cada refresco del pipeline:
# MAGIC 1. Etiquetas de tabla de bronze desde `source_manifest`.
# MAGIC 2. Etiquetas y descripciones de `gobierno/contrato_gobierno.yml`.
# MAGIC 3. Decisiones APROBADAS por el steward en `gobierno.review_decisions`
# MAGIC    (humano en el circuito, POL-10). Lo aprobado que aun no esta en el
# MAGIC    contrato se aplica, pero queda un AVISO: el repositorio debe ponerse al dia.
# MAGIC
# MAGIC Idempotente: aplicar dos veces el mismo contrato deja el mismo estado. Si
# MAGIC alguien cambio una etiqueta a mano, esta ejecucion la devuelve a lo declarado.

# COMMAND ----------

# MAGIC %pip install pyyaml==6.0.2 --quiet

# COMMAND ----------

import sys

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("ruta_bundle", "")
dbutils.widgets.text("run_id", "manual")


def ruta_del_bundle() -> str:
    ruta = dbutils.widgets.get("ruta_bundle").rstrip("/")
    if ruta:
        return ruta
    cuaderno = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    return "/Workspace" + cuaderno.split("/src/")[0]


catalogo = dbutils.widgets.get("catalogo")
run_id = dbutils.widgets.get("run_id")
raiz = ruta_del_bundle()
sys.path.insert(0, f"{raiz}/src/comun")

import contrato as ctr  # noqa: E402

spark.sql(f"USE CATALOG {catalogo}")

# COMMAND ----------

tipos = {
    f"{r.table_schema}.{r.table_name}".lower(): r.table_type
    for r in spark.sql("""
        SELECT table_schema, table_name, table_type
        FROM information_schema.tables
        WHERE table_schema IN ('bronze', 'silver', 'gold')
    """).collect()
}

manifiesto = [r.asDict() for r in spark.table("gobierno.source_manifest").collect()]
contrato = ctr.cargar(f"{raiz}/gobierno/contrato_gobierno.yml")

sentencias = ctr.sentencias_bronze(manifiesto, tipos)
del_contrato, ausentes = ctr.sentencias_contrato(contrato, tipos)
sentencias += del_contrato

for sql in sentencias:
    spark.sql(sql)
print(f"{len(sentencias)} sentencias del contrato aplicadas")
if ausentes:
    print("Tablas del contrato que aun no existen:", ", ".join(ausentes))

# COMMAND ----------

# Humano en el circuito: solo lo APROBADO se aplica
aprobadas = spark.sql("""
    SELECT q.sugerencia_id, q.tabla, q.columna, q.etiqueta, d.valor_final
    FROM gobierno.review_queue     AS q
    JOIN gobierno.review_decisions AS d USING (sugerencia_id)
    WHERE d.decision = 'APROBADA'
""").collect()

columnas_contrato = {
    (t.lower(), c, e)
    for t, cfg in contrato["tablas"].items()
    for c, ccfg in ((cfg or {}).get("columnas") or {}).items()
    for e in (ccfg or {})
}

avisos = []
for d in aprobadas:
    tabla = d.tabla.lower()
    if tabla not in tipos:
        continue
    alter = f"ALTER {ctr.tipo_alter(tipos[tabla])} {tabla}"
    spark.sql(f"{alter} ALTER COLUMN `{d.columna}` SET TAGS ('{d.etiqueta}' = '{d.valor_final}')")
    if (tabla, d.columna, d.etiqueta) not in columnas_contrato:
        avisos.append((d.sugerencia_id, f"{tabla}.{d.columna}", d.etiqueta, d.valor_final))

spark.sql("""
    UPDATE gobierno.review_queue
    SET estado = 'DECIDIDA'
    WHERE estado = 'PENDIENTE'
      AND sugerencia_id IN (SELECT sugerencia_id FROM gobierno.review_decisions)
""")

for sugerencia_id, objeto, etiqueta, valor in avisos:
    spark.sql("""
        INSERT INTO gobierno.validation_results
        VALUES (:run_id, current_timestamp(), 'decision_fuera_de_contrato', 'gobierno', :objeto,
                'presente en contrato_gobierno.yml', :obtenido, 'AVISO', 'POL-10',
                'Aplicada por decision del steward; incorporar al contrato en el proximo pull request')
    """, args={"run_id": run_id, "objeto": objeto, "obtenido": f"{etiqueta}={valor} ({sugerencia_id})"})

print(f"{len(aprobadas)} decisiones aplicadas · {len(avisos)} pendientes de incorporar al contrato")
