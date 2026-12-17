# Olist Lakehouse gobernado · Databricks

Lakehouse completo sobre **Databricks + Unity Catalog** para el marketplace
brasileño **Olist**, construido con **DAB** — *Declarative Automation Bundles*, antes *Databricks
Asset Bundles* y gobernado en **cuatro
niveles**: de las políticas de la organización a la evidencia persistida de cada carga.

## Un proyecto DAB en cinco pilares

| Pilar | Dónde |
|---|---|
| 1 · Estructura estandarizada | árbol fijo, comprobado por `scripts/dab.py verificar` |
| 2 · Orquestación declarativa | `databricks.yml` + `resources/` |
| 3 · Pipelines desde plantillas | `dab/fuentes.yml` → `src/pipeline/bronze/` |
| 4 · Despliegue automatizado | targets `dev`/`ci`/`prod` + `.github/workflows/` |
| 5 · Gobierno integrado | `gobierno/`, `src/gobierno/`, `permissions` |

Detalle en `docs/dab.md`.

Diez fuentes (9 CSV de Olist + un export de CRM sintético con datos personales
ficticios), arquitectura medallion en un solo pipeline declarativo, modelo
estrella de 6 dimensiones y 4 hechos, y gobierno *native first* con
*governance as code* donde hace falta.

## Estructura

```
databricks.yml            DAB pilar 2: variables, permisos, sync y tres targets
dab/                      DAB pilar 3: definicion de fuentes y plantilla de bronze
resources/                pipeline olist_medallion y cuatro jobs (incl. olist_documental)
src/pipeline/             bronze (11, generado) · silver (18, incl. registro maestro) · gold (10)
src/gobierno/             etiquetas gobernadas, funciones, políticas ABAC, RLS clásico,
                          contrato, preflight y cierre
src/calidad/              validaciones y matriz de homologación (QA)
src/consumo/              vistas, metric view, Genie
src/descubrimiento/       diccionario de datos en Excel y propuesta de clasificación
src/documental/           capítulo extra: catálogo documental, estados, retención y texto
src/comun/                código puro compartido (probado con pytest)
gobierno/                 NIVEL 1 como código: glosario, CDE, RACI, políticas (con área
                          DAMA), áreas DAMA, tipos documentales, manifiesto de fuentes
                          y contrato_gobierno.yml
scripts/                  estructura, landing, verificaciones, auditoría, azul-verde
tests/                    pruebas unitarias (sin Databricks)
.github/workflows/        ci · produccion · limpieza · diccionario
```

## Los cuatro niveles de gobierno

| Nivel | Qué | Dónde |
|---|---|---|
| 1 · Enterprise | Políticas, owners, stewards, CDE, glosario, RACI | `gobierno/*.csv`, `contrato_gobierno.yml` |
| 2 · Nativo Databricks | Unity Catalog: RBAC, etiquetas gobernadas, clasificación, ABAC, máscaras/RLS, linaje, auditoría, certificación, expectativas | `scripts/01_crear_estructura.sql`, `src/gobierno/0*.sql` |
| 3 · Proyecto como código | Controles del caso de uso con evidencia persistida | 9 tablas en `gobierno.*`, `src/calidad/`, `aplicar_contrato.py` |
| 4 · Consumo | Gold certificada, metric view, Genie, dashboards, Power BI | `src/consumo/`, esquema `consumo` |

## DAMA-DMBOK

Las 17 políticas de `gobierno/politicas.csv` declaran su área DAMA y la CI
comprueba que las 11 áreas de `gobierno/dama_areas.csv` estén cubiertas.
Datos maestros: `silver.int_cliente_maestro` (reglas de supervivencia R1-R4).
Gestión documental: capítulo extra, `docs/documental.md`.

## Puesta en marcha

```bash
# 0. Grupos (Settings > Identity and access > Groups):
#    olist_ingenieria, olist_gobierno, olist_analistas, olist_analistas_sp

# 1. Estructura (una vez, editor SQL, "Run all")
scripts/01_crear_estructura.sql

# 2. CLI y validación (DAB: estructura + bundle)
python scripts/dab.py verificar
databricks auth login --host https://<workspace>.cloud.databricks.com
databricks bundle validate -t dev

# 3. Landing
./scripts/subir_landing.sh olist_dev          # Windows: .\scripts\subir_landing.ps1

# 4. Desplegar y ejecutar
databricks bundle deploy -t dev
databricks bundle run olist_gobierno -t dev
databricks bundle run olist_carga_diaria -t dev
databricks bundle run olist_descubrimiento -t dev

# 5. Capítulo extra: gestión documental
./scripts/subir_documentos.sh olist_dev
databricks bundle run olist_documental -t dev
```

## Reglas que no se negocian

1. **Nada se crea a mano.** Si no está en el bundle o en un `.sql` versionado, no existe.
   Y bronze no se escribe: se declara en `dab/fuentes.yml` y se genera.
2. **La historia SCD2 no se reinicia.** `pipelines.reset.allowed = false` en
   `silver.sellers_historia` y `bronze.sellers_cambios`: el refresco completo las respeta.
3. **Las reglas de negocio viven en `silver.int_pedidos_enriquecidos` y solo ahí.**
4. **Las máscaras las deciden las etiquetas, no las tablas.** Columna nueva con
   `pii = email` → enmascarada sin tocar ninguna política.
5. **La máquina propone, el steward decide.** Ninguna etiqueta sugerida se aplica
   sin una fila en `gobierno.review_decisions`.
6. **Quien ejecuta el pipeline nunca está en `olist_analistas`.** Lo impide el preflight.
7. **El token nunca se versiona.** `.databrickscfg` y `.env` están en `.gitignore`.

## Verificación

El mismo importe en las tres capas (13 591 643,70):

```sql
SELECT
  (SELECT round(sum(CAST(price AS DECIMAL(12,2))),2) FROM olist_dev.bronze.order_items) AS bronze,
  (SELECT round(sum(precio),2)     FROM olist_dev.silver.stg_order_items)               AS silver,
  (SELECT round(sum(venta_neta),2) FROM olist_dev.gold.fct_sales)                       AS gold;
```

Y la evidencia: `gobierno.processing_runs`, `gobierno.validation_results`,
`gobierno.acceptance_checks`.
