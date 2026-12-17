# Databricks notebook source
# MAGIC %md
# MAGIC # Preflight: controles ANTES de tocar un solo dato
# MAGIC Si alguno falla, el job se detiene antes del pipeline.
# MAGIC 1. La identidad que ejecuta NO pertenece a `olist_analistas`. Si perteneciera,
# MAGIC    las politicas ABAC le aplicarian mascaras y los refrescos podrian leer
# MAGIC    datos enmascarados.
# MAGIC 2. El marco de gobierno existe (se ejecuto el job `olist_gobierno`).
# MAGIC 3. Cada carpeta de la landing declarada en `source_manifest` tiene archivos.
# MAGIC
# MAGIC Despues abre el registro de la ejecucion en `gobierno.processing_runs`.

# COMMAND ----------

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("target", "dev")
dbutils.widgets.text("git_sha", "local")
dbutils.widgets.text("run_id", "manual")
dbutils.widgets.text("job", "olist_carga_diaria")

catalogo = dbutils.widgets.get("catalogo")
run_id = dbutils.widgets.get("run_id")
problemas = []

# COMMAND ----------

# 1. Identidad fuera del grupo enmascarado
grupo_analistas = "olist_analistas"
if spark.sql(f"SELECT is_account_group_member('{grupo_analistas}') AS m").first().m:
    problemas.append(
        f"La identidad {spark.sql('SELECT current_user() AS u').first().u} pertenece a "
        f"{grupo_analistas}: salga del grupo antes de ejecutar el pipeline.")

# 2. Marco de gobierno
existentes = {r.tableName for r in spark.sql(f"SHOW TABLES IN {catalogo}.gobierno").collect()}
for requerida in ("processing_runs", "validation_results", "source_manifest", "processing_config"):
    if requerida not in existentes:
        problemas.append(f"Falta {catalogo}.gobierno.{requerida}: ejecute antes el job olist_gobierno.")

# 3. Landing con archivos
if "source_manifest" in existentes:
    landing = f"/Volumes/{catalogo}/landing/archivos"
    for fila in spark.table(f"{catalogo}.gobierno.source_manifest").collect():
        try:
            archivos = [f for f in dbutils.fs.ls(f"{landing}/{fila.ruta_landing}") if f.size > 0]
        except Exception:  # noqa: BLE001 - la carpeta no existe
            archivos = []
        if not archivos:
            problemas.append(f"Sin archivos en {landing}/{fila.ruta_landing} ({fila.fuente}).")

if problemas:
    raise RuntimeError("PREFLIGHT FALLIDO\n  - " + "\n  - ".join(problemas))

# COMMAND ----------

spark.sql(f"""
  INSERT INTO {catalogo}.gobierno.processing_runs
    (run_id, job, target, git_sha, ejecutado_por, inicio, estado)
  VALUES (:run_id, :job, :target, :git_sha, current_user(), current_timestamp(), 'EN_CURSO')
""", args={
    "run_id": run_id,
    "job": dbutils.widgets.get("job"),
    "target": dbutils.widgets.get("target"),
    "git_sha": dbutils.widgets.get("git_sha"),
})
print(f"Preflight correcto. Ejecucion {run_id} registrada.")
