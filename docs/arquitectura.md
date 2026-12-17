# Arquitectura del lakehouse Olist

## Espacio de nombres en Unity Catalog

Un catálogo por entorno, los mismos esquemas en cada uno:

| Catálogo | Uso | Quién escribe |
|---|---|---|
| `olist_dev` | Desarrollo | cada estudiante, con `bundle deploy -t dev` |
| `olist_ci` | Integración continua y lado VERDE del azul-verde | `ci.yml` |
| `olist_prod` | Producción (lado AZUL) | `produccion.yml` y el job programado |

| Esquema | Contrato | No se hace |
|---|---|---|
| `landing` | Volumen `archivos`: los archivos tal como llegan | Editar archivos ya cargados |
| `bronze` | Copia fiel, todo `STRING`, tres columnas de auditoría | Ninguna transformación |
| `silver` | Renombrar, tipar, deduplicar (`stg_*`); unir y reglas (`int_*`); SCD2 | Exponer al consumo |
| `gold` | Modelo estrella con claves sustitutas y medidas aditivas | Lógica de negocio nueva |
| `consumo` | Vistas, metric view, tablas de consumo | Leer bronze o silver |
| `gobierno` | Marco del Nivel 1 y evidencia del Nivel 3 | Reemplazar tablas de evidencia |

## Un pipeline, tres capas

`resources/olist_medallion.pipeline.yml` declara un solo pipeline serverless con
todo `src/pipeline/**`. El motor lee las dependencias entre tablas y decide el
orden. Bronze son *streaming tables* con Auto Loader (`read_files`): solo procesan
archivos nuevos. Silver y gold son *materialized views*: el motor las refresca de
forma incremental cuando puede, sin lógica incremental escrita a mano.

## Convenciones

```
bronze.<entidad>              bronze.orders
silver.stg_<entidad>          silver.stg_orders
silver.int_<descripcion>      silver.int_pedidos_enriquecidos
gold.dim_<entidad>            gold.dim_customer
gold.fct_<proceso>            gold.fct_sales
<entidad>_sk                  md5 del valor de negocio
COMMENT 'Grano: ...'          obligatorio en silver y gold (puerta 2 de la CI)
```

## Grano de los hechos

| Tabla | Grano | Filas |
|---|---|---|
| `fct_sales` | `order_id` + `numero_item` | 112 650 |
| `fct_payments` | `order_id` + `secuencia_pago` | 103 886 |
| `fct_delivery` | `order_id`, solo entregados | 96 476 |
| `fct_reviews` | `review_id`, deduplicado | 98 410 |

## Matriz de bus

|  | dim_date | dim_customer | dim_product | dim_category | dim_seller | dim_geography |
|---|---|---|---|---|---|---|
| `fct_sales` | X | X | X | X | X | |
| `fct_payments` | X | X | | | | |
| `fct_delivery` | X X | X | | | | X |
| `fct_reviews` | X | X | | | | |

## Decisiones de modelado

- **La trampa de `customer_id`**: en Olist identifica el pedido; `customer_unique_id`, a la persona. Se invierten en silver.
- **Preagregar antes de unir**: defensa contra la trampa de abanico.
- **`LEFT JOIN` en silver, `INNER JOIN` en gold.**
- **`coalesce` en todas las medidas**: cero no es ausencia.
- **Ninguna medida no aditiva almacenada**: el ticket medio vive en la metric view.
- **`dim_category` desde `int_items_enriquecidos`**, no desde la traducción.
- **`int_geografia` es la unión de tres orígenes.**

## Decisiones de plataforma y gobierno

- **`DECIMAL(12,2)` para el dinero** desde silver: el contraste de tres capas es al céntimo.
- **Esquema explícito en bronze** (`schema =>` en `read_files`): el BOM del CSV de
  traducciones deja de importar y el contrato de la fuente queda escrito.
- **Minimización en gold**: dirección, fecha de nacimiento y comentarios libres no
  salen de silver; el rango de edad se calcula en silver.
- **`estado_cliente` en los hechos**: habilita el filtro de filas por región.
- **Azul-verde con vistas, no con `CLONE`**: las tablas con ABAC no se clonan.
