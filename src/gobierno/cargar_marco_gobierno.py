# Databricks notebook source
# MAGIC %md
# MAGIC # Nivel 1 -> Unity Catalog: el marco de gobierno como tablas
# MAGIC 1. Crea las tablas de evidencia del Nivel 3 (`00_tablas_gobierno.sql`).
# MAGIC 2. Carga los CSV de `gobierno/` (glosario, CDE, RACI, politicas, manifiesto,
# MAGIC    configuracion, valores de referencia y cifras de referencia).
# MAGIC
# MAGIC Los CSV mandan: cada ejecucion reemplaza el contenido de estas tablas por
# MAGIC lo que esta en el repositorio. El historial Delta (`DESCRIBE HISTORY`)
# MAGIC conserva cada version: es la auditoria de los cambios del marco.

# COMMAND ----------

import sys
from pathlib import Path

import pandas as pd

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("ruta_bundle", "")


def ruta_del_bundle() -> str:
    ruta = dbutils.widgets.get("ruta_bundle").rstrip("/")
    if ruta:
        return ruta
    cuaderno = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    return "/Workspace" + cuaderno.split("/src/")[0]


catalogo = dbutils.widgets.get("catalogo")
raiz = ruta_del_bundle()
sys.path.insert(0, f"{raiz}/src/comun")
from sql_utils import ejecutar_archivo  # noqa: E402

# COMMAND ----------

ejecutar_archivo(spark, f"{raiz}/src/gobierno/00_tablas_gobierno.sql", {"catalogo": catalogo})

# COMMAND ----------

DESCRIPCIONES = {
    "glosario":           "Nivel 1. Grano: una fila por termino de negocio o de sistema.",
    "cde":                "Nivel 1. Grano: una fila por elemento critico de datos.",
    "raci":               "Nivel 1. Grano: una fila por actividad de gobierno.",
    "politicas":          "Nivel 1. Grano: una fila por politica, con el artefacto que la implementa.",
    "source_manifest":    "Nivel 3. Grano: una fila por fuente de datos con su responsable y filas esperadas.",
    "processing_config":  "Nivel 3. Grano: una fila por parametro de procesamiento.",
    "reference_values":   "Nivel 3. Grano: una fila por valor permitido de un dominio de valores.",
    "cifras_referencia":  "Nivel 3. Grano: una fila por KPI del tablero actual que debe reproducir gold.",
    "dama_areas":         "Nivel 1. Grano: una fila por area de conocimiento DAMA-DMBOK con su cobertura.",
    "tipos_documentales": "Nivel 1. Grano: una fila por tipo documental: formatos, retencion y responsables.",
}

for nombre, descripcion in DESCRIPCIONES.items():
    archivo = Path(raiz) / "gobierno" / f"{nombre}.csv"
    datos = pd.read_csv(archivo, dtype=str, keep_default_na=False)
    tabla = f"{catalogo}.gobierno.{nombre}"
    (spark.createDataFrame(datos)
          .write.mode("overwrite")
          .option("overwriteSchema", "true")
          .saveAsTable(tabla))
    spark.sql(f"COMMENT ON TABLE {tabla} IS '{descripcion}'")
    print(f"{tabla:<45} {len(datos):>4} filas")
