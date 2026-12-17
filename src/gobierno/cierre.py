# Databricks notebook source
# MAGIC %md
# MAGIC # Cierre: la ejecucion deja constancia de si misma
# MAGIC Corre SIEMPRE (`run_if: ALL_DONE`), tambien cuando una tarea anterior fallo.
# MAGIC Consulta el estado de cada tarea en la API de Jobs, cuenta filas por capa y
# MAGIC cierra la fila de `gobierno.processing_runs` que abrio el preflight.
# MAGIC Si alguna tarea fallo, el cierre termina en rojo para que el job no
# MAGIC aparezca como correcto.

# COMMAND ----------

import json

from databricks.sdk import WorkspaceClient

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("run_id", "manual")
catalogo = dbutils.widgets.get("catalogo")
run_id = dbutils.widgets.get("run_id")
spark.sql(f"USE CATALOG {catalogo}")

# COMMAND ----------

estados = {}
if run_id.isdigit():
    ejecucion = WorkspaceClient().jobs.get_run(int(run_id))
    for tarea in ejecucion.tasks or []:
        if tarea.task_key == "cierre":
            continue
        resultado = tarea.state.result_state.value if tarea.state and tarea.state.result_state else "SIN_RESULTADO"
        estados[tarea.task_key] = resultado

fallidas = [t for t, r in estados.items() if r not in ("SUCCESS", "SUCCESS_WITH_FAILURES")]


def filas(esquema: str) -> int:
    tablas = [r.tableName for r in spark.sql(f"SHOW TABLES IN {esquema}").collect() if not r.isTemporary]
    total = 0
    for t in tablas:
        try:
            total += spark.table(f"{esquema}.{t}").count()
        except Exception:  # noqa: BLE001 - tabla aun no materializada
            pass
    return total


fallas_validacion = spark.sql(
    "SELECT count(*) FROM gobierno.validation_results WHERE run_id = :r AND resultado = 'FALLA'",
    args={"r": run_id}).first()[0]

spark.sql("""
    UPDATE gobierno.processing_runs
    SET fin = current_timestamp(),
        estado = :estado,
        filas_bronze = :b, filas_silver = :s, filas_gold = :g,
        validaciones_fallidas = :v,
        detalle = :detalle
    WHERE run_id = :r
""", args={
    "estado": "FALLA" if fallidas else "OK",
    "b": filas("bronze"), "s": filas("silver"), "g": filas("gold"),
    "v": int(fallas_validacion),
    "detalle": json.dumps(estados),
    "r": run_id,
})

print(json.dumps(estados, indent=2))
if fallidas:
    raise RuntimeError(f"Tareas fallidas: {fallidas}")
