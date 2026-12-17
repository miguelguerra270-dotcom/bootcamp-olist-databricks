# Databricks notebook source
# MAGIC %md
# MAGIC # Extraer el texto de los documentos (POL-15)
# MAGIC El **contenido** de un documento tambien es un dato: se puede buscar, clasificar
# MAGIC y gobernar. Este cuaderno lee cada documento registrado y guarda su texto en
# MAGIC `gobierno.contenido_documental`, **una vez por contenido distinto** (sha256):
# MAGIC un duplicado no se vuelve a procesar.
# MAGIC
# MAGIC | Formato | Metodo por defecto | Alternativa |
# MAGIC |---|---|---|
# MAGIC | PDF  | `pypdf` | `ai_parse_document` (si la region y el plan lo permiten) |
# MAGIC | DOCX | `python-docx` | `ai_parse_document` |
# MAGIC | MD / TXT | lectura directa | - |
# MAGIC
# MAGIC Los RECHAZADO y RETIRADO no se procesan: un archivo sin tipo conocido no se lee.

# COMMAND ----------

# MAGIC %pip install --quiet pypdf==5.1.0 python-docx==1.1.2

# COMMAND ----------

import re
from datetime import datetime, timezone

from docx import Document
from pypdf import PdfReader

dbutils.widgets.text("catalogo", "olist_dev")
dbutils.widgets.dropdown("metodo", "local", ["local", "ai_parse_document"])
catalogo = dbutils.widgets.get("catalogo")
metodo = dbutils.widgets.get("metodo")
spark.sql(f"USE CATALOG {catalogo}")

PII = re.compile(r"[^@\s]+@[^@\s]+\.[a-z]{2,}|\+?\d{2}\s?\d{2}\s?9?\d{4}-?\d{4}", re.I)

pendientes = spark.sql("""
    SELECT c.sha256, min(c.ruta) AS ruta, min(c.extension_archivo) AS extension_archivo
    FROM gobierno.catalogo_documental AS c
    LEFT ANTI JOIN gobierno.contenido_documental AS t ON c.sha256 = t.sha256
    WHERE c.estado NOT IN ('RECHAZADO', 'RETIRADO')
    GROUP BY c.sha256
""").collect()
print(f"{len(pendientes)} contenido(s) nuevo(s) por extraer")

# COMMAND ----------


def extraer_local(ruta: str, extension_archivo: str) -> tuple[str, str]:
    """Texto de un archivo del volumen con librerias de Python."""
    local = ruta.replace("dbfs:", "")
    if extension_archivo == "pdf":
        return "\n".join(p.extract_text() or "" for p in PdfReader(local).pages), "pypdf"
    if extension_archivo == "docx":
        return "\n".join(p.text for p in Document(local).paragraphs), "python-docx"
    with open(local, encoding="utf-8") as f:
        return f.read(), "texto"


def extraer_ia(ruta: str) -> tuple[str, str]:
    """Texto con ai_parse_document. Opcional: depende de la region y del plan."""
    fila = spark.sql(f"""
        SELECT concat_ws('\\n', transform(
                 try_cast(ai_parse_document(content):document:elements AS ARRAY<VARIANT>),
                 e -> e:content::STRING)) AS texto
        FROM read_files('{ruta}', format => 'binaryFile')
    """).first()
    return fila.texto or "", "ai_parse_document"


filas = []
for p in pendientes:
    if metodo == "ai_parse_document" and p.extension_archivo in ("pdf", "docx"):
        texto, como = extraer_ia(p.ruta)
    else:
        texto, como = extraer_local(p.ruta, p.extension_archivo)
    filas.append((p.sha256, p.ruta, texto, len(texto), bool(PII.search(texto)), como,
                  datetime.now(timezone.utc)))
    print(f"  {como:<18} {len(texto):>6} car.  {p.ruta.rsplit('/', 1)[-1]}")

# COMMAND ----------

if filas:
    (spark.createDataFrame(filas, spark.table("gobierno.contenido_documental").schema)
          .write.mode("append").saveAsTable("gobierno.contenido_documental"))

display(spark.sql("""
    SELECT c.tipo, c.nombre_archivo, t.metodo, t.n_caracteres, t.contiene_pii
    FROM gobierno.contenido_documental AS t
    JOIN gobierno.catalogo_documental AS c ON c.sha256 = t.sha256 AND c.ruta = t.ruta
    ORDER BY c.tipo, c.nombre_archivo
"""))
