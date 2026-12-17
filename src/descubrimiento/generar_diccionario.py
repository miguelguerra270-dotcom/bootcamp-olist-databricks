# Databricks notebook source
# MAGIC %md
# MAGIC # Descubrimiento automatizado: el diccionario de datos en Excel
# MAGIC El diccionario no se escribe a mano: se genera leyendo los metadatos y
# MAGIC se valida. Este cuaderno lee `information_schema` (tablas, columnas, comentarios, etiquetas),
# MAGIC perfila cada columna de silver y gold, y une el glosario y los CDE.
# MAGIC
# MAGIC Salidas:
# MAGIC - `gobierno.diccionario_datos` (tabla, consultable por Genie)
# MAGIC - `/Volumes/<catalogo>/gobierno/documentos/diccionario_datos_<fecha>.xlsx`
# MAGIC
# MAGIC La IA (Databricks Assistant, o Codex/Cursor con el servidor MCP de Databricks)
# MAGIC entra despues: redacta las descripciones vacias. Lo que propone pasa por el
# MAGIC contrato y un pull request; nunca se escribe directamente en el catalogo.

# COMMAND ----------

# MAGIC %pip install openpyxl==3.1.5 --quiet

# COMMAND ----------

import io
from datetime import date

import pandas as pd

dbutils.widgets.text("catalogo", "olist_dev")
catalogo = dbutils.widgets.get("catalogo")
spark.sql(f"USE CATALOG {catalogo}")
ESQUEMAS = "('bronze', 'silver', 'gold', 'consumo')"

# COMMAND ----------

tablas = spark.sql(f"""
    SELECT table_schema AS esquema, table_name AS tabla, table_type AS tipo,
           comment AS descripcion, table_owner AS owner_tecnico
    FROM information_schema.tables
    WHERE table_schema IN {ESQUEMAS}
    ORDER BY 1, 2
""").toPandas()

columnas = spark.sql(f"""
    SELECT c.table_schema AS esquema, c.table_name AS tabla, c.column_name AS columna,
           c.ordinal_position AS posicion, c.full_data_type AS tipo_dato,
           c.is_nullable AS admite_nulos, c.comment AS descripcion
    FROM information_schema.columns AS c
    WHERE c.table_schema IN {ESQUEMAS}
    ORDER BY 1, 2, 4
""").toPandas()

etiquetas = spark.sql(f"""
    SELECT schema_name AS esquema, table_name AS tabla, column_name AS columna,
           concat_ws(', ', collect_list(concat(tag_name, '=', coalesce(tag_value, '')))) AS etiquetas
    FROM information_schema.column_tags
    WHERE schema_name IN {ESQUEMAS}
    GROUP BY ALL
""").toPandas()

columnas = columnas.merge(etiquetas, on=["esquema", "tabla", "columna"], how="left")

# COMMAND ----------

# Perfil de silver y gold: nulos, distintos aproximados, minimo y maximo.
# Una sola pasada por tabla. bronze no se perfila: todo es texto.
perfiles = []
for (esquema, tabla), grupo in columnas[columnas.esquema.isin(["silver", "gold"])].groupby(["esquema", "tabla"]):
    cols = [c for c in grupo.columna if not c.startswith("_")][:60]
    expresiones = ["count(*) AS __filas"]
    for i, c in enumerate(cols):
        expresiones += [f"count(`{c}`) AS n{i}", f"approx_count_distinct(`{c}`) AS d{i}",
                        f"CAST(min(`{c}`) AS STRING) AS mn{i}", f"CAST(max(`{c}`) AS STRING) AS mx{i}"]
    try:
        r = spark.sql(f"SELECT {', '.join(expresiones)} FROM {esquema}.{tabla}").first()
    except Exception as error:  # noqa: BLE001 - p. ej. columnas de tipo complejo
        print(f"Sin perfil para {esquema}.{tabla}: {type(error).__name__}")
        continue
    for i, c in enumerate(cols):
        filas = r["__filas"] or 1
        perfiles.append({
            "esquema": esquema, "tabla": tabla, "columna": c, "filas": r["__filas"],
            "pct_nulos": round(100 * (1 - r[f"n{i}"] / filas), 2),
            "distintos_aprox": r[f"d{i}"], "minimo": r[f"mn{i}"], "maximo": r[f"mx{i}"],
        })

diccionario = columnas.merge(pd.DataFrame(perfiles), on=["esquema", "tabla", "columna"], how="left")
diccionario["descripcion_pendiente"] = diccionario.descripcion.isna() | (diccionario.descripcion == "")

# COMMAND ----------

spark.createDataFrame(diccionario.astype(str)).write.mode("overwrite") \
     .option("overwriteSchema", "true").saveAsTable("gobierno.diccionario_datos")
spark.sql("COMMENT ON TABLE gobierno.diccionario_datos IS "
          "'Descubrimiento. Grano: una fila por columna de bronze, silver, gold y consumo, con perfil y etiquetas.'")

# Un .xlsx es un zip: al cerrarlo, openpyxl vuelve atras en el archivo para
# completar cabeceras. Los volumenes de Unity Catalog solo admiten escritura
# secuencial (OSError: [Errno 5] Input/output error). Por eso el libro se
# arma en memoria y se escribe en el volumen de una sola pasada.
ruta = f"/Volumes/{catalogo}/gobierno/documentos/diccionario_datos_{date.today():%Y%m%d}.xlsx"
memoria = io.BytesIO()
with pd.ExcelWriter(memoria, engine="openpyxl") as excel:
    tablas.to_excel(excel, sheet_name="Tablas", index=False)
    diccionario.to_excel(excel, sheet_name="Columnas", index=False)
    for hoja in ("glosario", "cde", "raci", "politicas", "source_manifest"):
        spark.table(f"gobierno.{hoja}").toPandas().to_excel(excel, sheet_name=hoja[:31], index=False)
with open(ruta, "wb") as destino:
    destino.write(memoria.getvalue())

pendientes = int(diccionario.descripcion_pendiente.sum())
print(f"{len(tablas)} tablas · {len(diccionario)} columnas · {pendientes} sin descripcion")
print(f"Excel: {ruta}")
