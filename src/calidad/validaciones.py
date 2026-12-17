# Databricks notebook source
# MAGIC %md
# MAGIC # Validaciones con evidencia persistida
# MAGIC Cada control escribe una fila en `gobierno.validation_results`, pase o no.
# MAGIC Controles de datos (grano unico, integridad referencial, valores permitidos,
# MAGIC contraste de importes) y controles de gobierno (deriva de etiquetas,
# MAGIC cobertura de mascaras, minimizacion y RLS clasico).
# MAGIC
# MAGIC Al final:
# MAGIC - si hay alguna FALLA, se retira la certificacion de gold y el job termina en rojo;
# MAGIC - si no, las tablas con `certificar: true` en el contrato quedan `certified` (POL-12).

# COMMAND ----------

# MAGIC %pip install pyyaml==6.0.2 --quiet

# COMMAND ----------

import sys
from datetime import datetime, timezone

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
config = {r.clave: r.valor for r in spark.table("gobierno.processing_config").collect()}
resultados = []


def valor(sql: str):
    return spark.sql(sql).first()[0]


def registrar(control, capa, objeto, esperado, obtenido, ok, politica="", detalle="", aviso=False):
    resultado = "OK" if ok else ("AVISO" if aviso else "FALLA")
    resultados.append((run_id, datetime.now(timezone.utc), control, capa, objeto,
                       str(esperado), str(obtenido), resultado, politica, detalle))
    print(f"{resultado:<6} {control:<32} {objeto:<45} esperado={esperado} obtenido={obtenido}")

# COMMAND ----------

# MAGIC %md ## 1. Recuentos de bronze contra el manifiesto de fuentes

# COMMAND ----------

for f in spark.table("gobierno.source_manifest").collect():
    filas = valor(f"SELECT count(*) FROM {f.tabla_bronze}")
    esperado = int(f.filas_esperadas)
    ok = filas >= esperado if f.comparacion == "minimo" else filas == esperado
    registrar("recuento_contra_manifiesto", "bronze", f.tabla_bronze,
              (">= " if f.comparacion == "minimo" else "") + str(esperado), filas, ok)

# COMMAND ----------

# MAGIC %md ## 2. El grano se mantiene (clave unica)

# COMMAND ----------

GRANOS = {
    "silver.stg_orders": "order_id",
    "silver.stg_order_reviews": "review_id",
    "silver.stg_clientes_crm": "customer_id",
    "silver.int_pedidos_enriquecidos": "order_id",
    "silver.int_items_enriquecidos": "order_id, numero_item",
    "silver.int_cliente_maestro": "customer_id",
    "gold.dim_customer": "customer_sk",
    "gold.dim_product": "product_sk",
    "gold.dim_category": "category_sk",
    "gold.dim_seller": "seller_sk",
    "gold.dim_geography": "geography_sk",
    "gold.dim_date": "date_sk",
    "gold.fct_sales": "order_id, numero_item",
    "gold.fct_payments": "order_id, secuencia_pago",
    "gold.fct_delivery": "order_id",
    "gold.fct_reviews": "review_id",
}
for tabla, clave in GRANOS.items():
    duplicados = valor(f"SELECT count(*) FROM (SELECT {clave} FROM {tabla} GROUP BY ALL HAVING count(*) > 1)")
    registrar("grano_unico", tabla.split(".")[0], f"{tabla} ({clave})", 0, duplicados, duplicados == 0)

# COMMAND ----------

# MAGIC %md ## 3. El dinero cuadra en las tres capas (CDE-01, CDE-06 · POL-06)

# COMMAND ----------

tolerancia = float(config.get("tolerancia_importe", "0"))
bronze = valor("SELECT round(sum(CAST(price AS DECIMAL(12, 2))), 2) FROM bronze.order_items")
silver = valor("SELECT round(sum(precio), 2) FROM silver.stg_order_items")
gold = valor("SELECT round(sum(venta_neta), 2) FROM gold.fct_sales")
registrar("contraste_importe_tres_capas", "gold", "venta_neta bronze/silver/gold",
          f"{bronze} = {bronze} = {bronze}", f"{bronze} / {silver} / {gold}",
          abs(bronze - silver) <= tolerancia and abs(bronze - gold) <= tolerancia, "POL-06")

pagos_bronze = valor("SELECT round(sum(CAST(payment_value AS DECIMAL(12, 2))), 2) FROM bronze.order_payments")
pagos_gold = valor("SELECT round(sum(importe_pago), 2) FROM gold.fct_payments")
registrar("contraste_pagos", "gold", "importe_pago bronze/gold", pagos_bronze, pagos_gold,
          abs(pagos_bronze - pagos_gold) <= tolerancia, "POL-06")

# COMMAND ----------

# MAGIC %md ## 4. Integridad referencial

# COMMAND ----------

RELACIONES = [
    ("gold.fct_sales", "customer_sk", "gold.dim_customer"),
    ("gold.fct_sales", "product_sk", "gold.dim_product"),
    ("gold.fct_sales", "category_sk", "gold.dim_category"),
    ("gold.fct_sales", "seller_sk", "gold.dim_seller"),
    ("gold.fct_sales", "date_sk", "gold.dim_date"),
    ("gold.fct_payments", "customer_sk", "gold.dim_customer"),
    ("gold.fct_delivery", "geography_sk", "gold.dim_geography"),
    ("gold.fct_delivery", "date_entrega_sk", "gold.dim_date"),
    ("gold.fct_reviews", "customer_sk", "gold.dim_customer"),
]
for hecho, clave, dimension in RELACIONES:
    huerfanas = valor(f"""
        SELECT count(*) FROM {hecho} AS f
        LEFT ANTI JOIN {dimension} AS d ON f.{clave} = d.{clave}
    """)
    registrar("integridad_referencial", "gold", f"{hecho}.{clave} -> {dimension}", 0, huerfanas, huerfanas == 0)

# COMMAND ----------

# MAGIC %md ## 5. Dominios de valores permitidos

# COMMAND ----------

DOMINIOS = [
    ("order_status", "silver.stg_orders", "estado_pedido"),
    ("payment_type", "silver.stg_order_payments", "tipo_pago"),
    ("review_score", "silver.stg_order_reviews", "CAST(puntuacion AS STRING)"),
    ("segmento", "silver.stg_clientes_crm", "segmento"),
]
for dominio, tabla, expresion in DOMINIOS:
    fuera = valor(f"""
        SELECT count(DISTINCT {expresion}) FROM {tabla}
        WHERE {expresion} IS NOT NULL
          AND {expresion} NOT IN (SELECT valor FROM gobierno.reference_values WHERE dominio_valor = '{dominio}')
    """)
    registrar("valores_de_referencia", "silver", f"{tabla} ({dominio})", 0, fuera, fuera == 0)

# COMMAND ----------

# MAGIC %md ## 6. Gobierno: la clasificacion aplicada coincide con el contrato (POL-01)

# COMMAND ----------

contrato = ctr.cargar(f"{raiz}/gobierno/contrato_gobierno.yml")

etiquetas_tabla = {
    (f"{r.schema_name}.{r.table_name}".lower(), r.tag_name): r.tag_value
    for r in spark.sql("SELECT schema_name, table_name, tag_name, tag_value FROM information_schema.table_tags").collect()
}
etiquetas_columna = {
    (f"{r.schema_name}.{r.table_name}".lower(), r.column_name, r.tag_name): r.tag_value
    for r in spark.sql("""SELECT schema_name, table_name, column_name, tag_name, tag_value
                          FROM information_schema.column_tags""").collect()
}

faltan = []
for tabla, cfg in contrato["tablas"].items():
    cfg = cfg or {}
    for e in ctr.ETIQUETAS_TABLA:
        if cfg.get(e) and etiquetas_tabla.get((tabla.lower(), e)) != cfg[e]:
            faltan.append(f"{tabla}:{e}")
    for columna, ccfg in (cfg.get("columnas") or {}).items():
        for e in ctr.ETIQUETAS_COLUMNA:
            if (ccfg or {}).get(e) and etiquetas_columna.get((tabla.lower(), columna, e)) != str(ccfg[e]):
                faltan.append(f"{tabla}.{columna}:{e}")
registrar("deriva_de_etiquetas", "gobierno", "contrato_gobierno.yml vs Unity Catalog", 0, len(faltan),
          not faltan, "POL-01", "; ".join(faltan[:20]))

# Cobertura de mascaras: en gold solo PII enmascarada o permitida, nunca prohibida
enmascarada = set(config["pii_enmascarada_en_gold"].split("|"))
prohibida = set(config["pii_prohibida_en_gold"].split("|"))
permitida = {"identificador"}
pii_gold = [(t, c, v) for (t, c, e), v in etiquetas_columna.items() if e == "pii" and t.startswith("gold.")]
sin_cobertura = [f"{t}.{c}={v}" for t, c, v in pii_gold if v not in enmascarada | permitida]
registrar("pii_gold_con_mascara", "gold", "columnas con etiqueta pii", 0, len(sin_cobertura),
          not sin_cobertura, "POL-02", "; ".join(sin_cobertura))

prohibidas = [f"{t}.{c}={v}" for t, c, v in pii_gold if v in prohibida]
nombres_prohibidos = valor("""
    SELECT count(*) FROM information_schema.columns
    WHERE table_schema = 'gold'
      AND column_name IN ('direccion', 'fecha_nacimiento', 'comentario', 'titulo_comentario')
""")
registrar("minimizacion_gold", "gold", "pii prohibida en gold", 0, len(prohibidas) + nombres_prohibidos,
          not prohibidas and nombres_prohibidos == 0, "POL-03")

# COMMAND ----------

# MAGIC %md ## 7. RLS clasico y consentimiento (POL-04, POL-11)

# COMMAND ----------

sin_consentimiento = valor("""
    SELECT count(*) FROM consumo.clientes_contacto AS c
    JOIN gold.dim_customer AS d USING (customer_id)
    WHERE NOT d.consentimiento_marketing
""")
registrar("contacto_solo_con_consentimiento", "consumo", "consumo.clientes_contacto", 0,
          sin_consentimiento, sin_consentimiento == 0, "POL-11")

try:
    filtros = valor("""SELECT count(*) FROM information_schema.row_filters
                       WHERE table_schema = 'consumo' AND table_name = 'clientes_contacto'""")
    mascaras = valor("""SELECT count(*) FROM information_schema.column_masks
                        WHERE table_schema = 'consumo' AND table_name = 'clientes_contacto'""")
    registrar("rls_clasico_presente", "consumo", "consumo.clientes_contacto", "1 filtro + 2 mascaras",
              f"{filtros} filtro + {mascaras} mascaras", filtros == 1 and mascaras == 2, "POL-04")
except Exception as error:  # noqa: BLE001 - vista no disponible en este workspace
    texto = " ".join(f"{r[0]} {r[1]}" for r in
                     spark.sql("DESCRIBE TABLE EXTENDED consumo.clientes_contacto").collect()).lower()
    registrar("rls_clasico_presente", "consumo", "consumo.clientes_contacto", "row filter presente",
              "presente" if "rf_estado_por_derechos" in texto else "no determinado",
              "rf_estado_por_derechos" in texto, "POL-04",
              f"information_schema no disponible: {type(error).__name__}", aviso=True)

# COMMAND ----------

# MAGIC %md ## 8. Historia SCD tipo 2 (POL-07)

# COMMAND ----------

vigentes = valor("SELECT count(*) FROM silver.sellers_historia WHERE __END_AT IS NULL")
vendedores = valor("SELECT count(DISTINCT seller_id) FROM silver.sellers_historia")
registrar("scd2_una_version_vigente", "silver", "silver.sellers_historia", vendedores, vigentes, vigentes == vendedores, "POL-07")
cerradas = valor("SELECT count(*) FROM silver.sellers_historia WHERE __END_AT IS NOT NULL")
registrar("scd2_versiones_cerradas", "silver", "silver.sellers_historia", "60 tras el lote 02", cerradas,
          True, "POL-07", "Informativo: 0 antes de subir sellers_cambios_lote_02.csv", aviso=True)

# COMMAND ----------

# MAGIC %md ## 9. Datos maestros: el registro unico del cliente (POL-14)

# COMMAND ----------

maestro = valor("SELECT count(*) FROM silver.int_cliente_maestro")
personas = valor("SELECT count(*) FROM gold.dim_customer")
registrar("maestro_cubre_todas_las_personas", "silver", "silver.int_cliente_maestro", personas, maestro,
          maestro == personas, "POL-14")
sin_regla = valor("SELECT count(*) FROM silver.int_cliente_maestro WHERE regla_ubicacion = 'sin_ubicacion'")
registrar("maestro_regla_aplicada", "silver", "silver.int_cliente_maestro.regla_ubicacion", 0, sin_regla,
          sin_regla == 0, "POL-14")
conflictos = valor("SELECT count_if(conflicto_estado) FROM silver.int_cliente_maestro")
registrar("maestro_conflictos_entre_fuentes", "silver", "silver.int_cliente_maestro.conflicto_estado",
          "informativo", conflictos, True, "POL-14", "Personas cuyo estado en el CRM difiere del pedido mas reciente",
          aviso=True)

# COMMAND ----------

# MAGIC %md ## Persistir la evidencia y decidir la certificacion

# COMMAND ----------

esquema = ("run_id string, ejecutado_en timestamp, control string, capa string, objeto string, "
           "esperado string, obtenido string, resultado string, politica_id string, detalle string")
spark.createDataFrame(resultados, esquema).write.mode("append").saveAsTable("gobierno.validation_results")

fallas = [r for r in resultados if r[7] == "FALLA"]
tipos = {f"{r.table_schema}.{r.table_name}".lower(): r.table_type for r in spark.sql(
    "SELECT table_schema, table_name, table_type FROM information_schema.tables WHERE table_schema = 'gold'").collect()}

for tabla, cfg in contrato["tablas"].items():
    if (cfg or {}).get("certificar") and tabla.lower() in tipos:
        spark.sql(ctr.sentencia_certificacion(tabla, tipos[tabla.lower()], certificar=not fallas))

print(f"\n{len(resultados)} controles · {len(fallas)} fallas")
if fallas:
    raise AssertionError("VALIDACIONES FALLIDAS: " + ", ".join(f"{r[2]}({r[4]})" for r in fallas))
print("Gold certificada.")
