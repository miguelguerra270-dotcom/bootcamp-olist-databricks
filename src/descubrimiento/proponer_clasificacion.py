# Databricks notebook source
# MAGIC %md
# MAGIC # La maquina propone, el steward decide (POL-10)
# MAGIC Dos fuentes de sugerencias, ambas hacia `gobierno.review_queue`:
# MAGIC 1. **Clasificacion de datos de Databricks** (`system.data_classification.results`),
# MAGIC    si esta activada en el catalogo. Detecta emails, telefonos, nombres...
# MAGIC 2. **Heuristica** sobre nombres de columna y una muestra de valores. Es el
# MAGIC    "motor" minimo; en produccion puede sustituirlo un agente de IA.
# MAGIC
# MAGIC Solo se encola lo que NO esta ya etiquetado igual y no tiene decision previa.
# MAGIC En la evidencia nunca se guardan valores reales completos.

# COMMAND ----------

import hashlib
import re
from datetime import datetime, timezone

dbutils.widgets.text("catalogo", "olist_dev")
catalogo = dbutils.widgets.get("catalogo")
spark.sql(f"USE CATALOG {catalogo}")

REGLAS_NOMBRE = [
    (r"e?mail", "email"), (r"tel(efono)?|phone|celular", "telefono"),
    (r"nombre|name(?!_lenght)", "nombre"), (r"direcc|address|calle", "direccion"),
    (r"nacimiento|birth", "fecha_nacimiento"), (r"coment|message|title", "texto_libre"),
]
REGLAS_VALOR = [
    (re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I), "email"),
    (re.compile(r"^\+?\d{2}\s?\d{2}\s?9?\d{4}-?\d{4}$"), "telefono"),
]
CLASE_A_PII = {"email_address": "email", "phone_number": "telefono", "person_name": "nombre",
               "name": "nombre", "location": "direccion", "address": "direccion",
               "date_of_birth": "fecha_nacimiento"}

# COMMAND ----------

ya_etiquetado = {
    (f"{r.schema_name}.{r.table_name}".lower(), r.column_name): r.tag_value
    for r in spark.sql("SELECT schema_name, table_name, column_name, tag_value "
                       "FROM information_schema.column_tags WHERE tag_name = 'pii'").collect()
}
ya_encolado = {r.sugerencia_id for r in spark.table("gobierno.review_queue").select("sugerencia_id").collect()}
sugerencias = []


def proponer(tabla, columna, valor, origen, confianza, evidencia):
    if ya_etiquetado.get((tabla, columna)) == valor:
        return
    sid = hashlib.md5(f"{tabla}|{columna}|pii|{valor}".encode()).hexdigest()
    if sid in ya_encolado or any(s[0] == sid for s in sugerencias):
        return
    sugerencias.append((sid, datetime.now(timezone.utc), origen, tabla, columna, "pii", valor,
                        confianza, evidencia, "PENDIENTE"))

# COMMAND ----------

# 1. Clasificacion automatica de Databricks (Public Preview; opcional)
try:
    for r in spark.sql(f"""
        SELECT schema_name, table_name, column_name, class_tag, confidence, frequency
        FROM system.data_classification.results
        WHERE catalog_name = '{catalogo}'
    """).collect():
        clase = r.class_tag.split(".")[-1].lower()
        if clase in CLASE_A_PII:
            proponer(f"{r.schema_name}.{r.table_name}".lower(), r.column_name, CLASE_A_PII[clase],
                     "clasificacion_databricks", r.confidence,
                     f"class_tag={r.class_tag}; frecuencia={r.frequency:.2f}")
    print("Resultados de clasificacion de Databricks incorporados")
except Exception as error:  # noqa: BLE001 - tabla de sistema no disponible o sin activar
    print(f"Clasificacion de Databricks no disponible ({type(error).__name__}); solo heuristica")

# COMMAND ----------

# 2. Heuristica sobre nombres y muestra de valores
columnas = spark.sql("""
    SELECT table_schema, table_name, column_name, data_type
    FROM information_schema.columns
    WHERE table_schema IN ('bronze', 'silver', 'gold') AND data_type = 'STRING'
      AND column_name NOT LIKE '\\_%'
""").collect()

for c in columnas:
    tabla = f"{c.table_schema}.{c.table_name}".lower()
    # Primero los valores (evidencia fuerte), despues el nombre (evidencia debil)
    muestra = [r[0] for r in spark.sql(
        f"SELECT `{c.column_name}` FROM {tabla} WHERE `{c.column_name}` IS NOT NULL LIMIT 200").collect()]
    for patron, valor in REGLAS_VALOR:
        coincidencias = sum(1 for v in muestra if patron.match(str(v).strip()))
        if muestra and coincidencias / len(muestra) >= 0.8:
            proponer(tabla, c.column_name, valor, "heuristica_ia", "HIGH",
                     f"{coincidencias}/{len(muestra)} valores de la muestra cumplen el patron de {valor}")
    for patron, valor in REGLAS_NOMBRE:
        if re.search(patron, c.column_name, re.I):
            proponer(tabla, c.column_name, valor, "heuristica_ia", "LOW", f"nombre de columna ~ /{patron}/")
            break

# COMMAND ----------

esquema = ("sugerencia_id string, detectado_en timestamp, origen string, tabla string, columna string, "
           "etiqueta string, valor_sugerido string, confianza string, evidencia string, estado string")
if sugerencias:
    spark.createDataFrame(sugerencias, esquema).write.mode("append").saveAsTable("gobierno.review_queue")
print(f"{len(sugerencias)} sugerencias nuevas en gobierno.review_queue")
display(spark.sql("SELECT origen, tabla, columna, valor_sugerido, confianza, evidencia "
                  "FROM gobierno.review_queue WHERE estado = 'PENDIENTE' ORDER BY tabla, columna"))
