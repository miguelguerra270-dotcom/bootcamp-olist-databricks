# Fuentes, landing y frescura

## Origen

| Archivo | Carpeta en la landing | Tabla bronze | Filas |
|---|---|---|---|
| `olist_orders_dataset.csv` | `olist/orders` | `bronze.orders` | 99 441 |
| `olist_order_items_dataset.csv` | `olist/order_items` | `bronze.order_items` | 112 650 |
| `olist_order_payments_dataset.csv` | `olist/order_payments` | `bronze.order_payments` | 103 886 |
| `olist_order_reviews_dataset.csv` | `olist/order_reviews` | `bronze.order_reviews` | 99 224 |
| `olist_customers_dataset.csv` | `olist/customers` | `bronze.customers` | 99 441 |
| `olist_products_dataset.csv` | `olist/products` | `bronze.products` | 32 951 |
| `olist_sellers_dataset.csv` | `olist/sellers` | `bronze.sellers` | 3 095 |
| `olist_geolocation_dataset.csv` | `olist/geolocation` | `bronze.geolocation` | 1 000 163 |
| `product_category_name_translation.csv` | `olist/category_translation` | `bronze.category_translation` | 71 |
| `clientes_crm.csv` (sintético, `;`) | `crm/clientes` | `bronze.clientes_crm` | 96 096 |
| `sellers_cambios_lote_*.csv` | `simulacion/sellers_cambios` | `bronze.sellers_cambios` | 3 095 (+60) |

La misma información, con owner, steward y sensibilidad, está en
`gobierno/source_manifest.csv` y se carga en `gobierno.source_manifest`. El
preflight la usa para comprobar que cada carpeta tiene archivos; la validación,
para comparar recuentos.

## Datos sintéticos

`scripts/generar_datos_sinteticos.py` (semilla fija) genera el CRM y los lotes de
vendedores. Ningún dato corresponde a una persona real; los correos usan dominios
reservados (`example.com/.org/.net`, RFC 2606).

## Auditoría de la ingesta

Toda tabla de bronze lleva:

- `_archivo_origen` — `_metadata.file_path`
- `_archivo_modificado_en` — `_metadata.file_modification_time`
- `_cargado_en` — `current_timestamp()` al procesar

## Frescura

`processing_config.frescura_horas_aviso = 24`. El dataset es histórico (2016-2018):
la referencia de frescura es `_cargado_en`, no las fechas del negocio.

## Camino a producción

En el laboratorio la landing es un volumen al que se suben CSV. En una empresa,
**Lakeflow Connect** (SQL Server, SharePoint, Salesforce...) o **Lakehouse
Federation** (Oracle, PostgreSQL) llenan bronze sin archivos intermedios. Lo que no
cambia: bronze copia fiel, una fuente = una entrada del manifiesto, owner y steward
antes de la primera carga.
