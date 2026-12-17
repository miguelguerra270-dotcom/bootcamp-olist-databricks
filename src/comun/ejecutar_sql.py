# Databricks notebook source
# MAGIC %md
# MAGIC # Ejecutor de SQL versionado
# MAGIC Ejecuta, en orden, los archivos `.sql` que recibe en el parametro `archivos`
# MAGIC (rutas relativas a la raiz del bundle, separadas por comas). Sustituye
# MAGIC `${catalogo}` y respeta la marca `-- @tolerar_existente`.
# MAGIC
# MAGIC Un solo ejecutor para todo el SQL de gobierno y consumo: el SQL vive en
# MAGIC archivos revisables en un pull request, no en celdas de notebook.

# COMMAND ----------

import sys

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.text("ruta_bundle", "")
dbutils.widgets.text("archivos", "")


def ruta_del_bundle() -> str:
    """Raiz de los archivos desplegados. En un job llega como parametro."""
    ruta = dbutils.widgets.get("ruta_bundle").rstrip("/")
    if ruta:
        return ruta
    cuaderno = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    return "/Workspace" + cuaderno.split("/src/")[0]


catalogo = dbutils.widgets.get("catalogo")
raiz = ruta_del_bundle()
sys.path.insert(0, f"{raiz}/src/comun")

from sql_utils import ejecutar_archivo  # noqa: E402

archivos = [a.strip() for a in dbutils.widgets.get("archivos").split(",") if a.strip()]
if not archivos:
    raise ValueError("El parametro 'archivos' esta vacio")

# COMMAND ----------

total = 0
for archivo in archivos:
    print(f"== {archivo}  (catalogo {catalogo})")
    total += ejecutar_archivo(spark, f"{raiz}/{archivo}", {"catalogo": catalogo})

print(f"\n{total} sentencias ejecutadas en {len(archivos)} archivo(s)")
