# Gobierno de datos: Native First + Governance as Code

## Preguntas que guían el diseño

| Pregunta | Respuesta en este proyecto |
|---|---|
| ¿Qué riesgo debo controlar? | Exposición de PII, cifras distintas entre tableros, pérdida de historia |
| ¿Qué política debo cumplir? | `gobierno/politicas.csv` (POL-01 a POL-12) |
| ¿Unity Catalog ya lo resuelve? | Sí para acceso, etiquetas, máscaras, linaje, auditoría. No para contraste contra el tablero actual ni humano en el circuito → Nivel 3 |
| ¿Qué evidencia debo guardar? | Las 9 tablas de `gobierno.*` |
| ¿Quién responde por el dato? | `owner_negocio` y `steward` (etiquetas gobernadas), RACI |
| ¿Qué debe monitorearse? | Expectativas del pipeline, `validation_results`, `acceptance_checks`, auditoría |

## Nivel 1 · Enterprise Governance

`gobierno/glosario.csv`, `cde.csv`, `raci.csv`, `politicas.csv`,
`source_manifest.csv` y `contrato_gobierno.yml`. Se revisan en pull request y el
job `olist_gobierno` los carga como tablas (con historial Delta).

## Nivel 2 · Native Databricks Governance

| Capacidad | Implementación |
|---|---|
| Access (RBAC) | `scripts/01_crear_estructura.sql`: grants por grupo; analistas solo gold y consumo |
| Ownership | `ALTER SCHEMA gobierno OWNER TO olist_gobierno`; etiquetas `owner_negocio` / `steward` |
| Governed Tags | `src/gobierno/01_etiquetas_gobernadas.sql` |
| Classification | Clasificación de datos de Databricks + heurística → `review_queue` |
| ABAC | `src/gobierno/03_politicas_abac.sql`: 3 máscaras + 1 filtro de filas por etiqueta |
| Masks / RLS | `src/gobierno/04_rls_clasico.sql`: filtro con tabla de derechos y máscaras por tabla |
| Lineage | Automático en Unity Catalog; `system.access.table_lineage` |
| Audit | `system.access.audit`; historial Delta de las tablas de gobierno |
| Certification | `system.certification_status = certified` solo si las validaciones pasan |
| DQ Monitoring | Expectativas del pipeline + `validation_results` (+ monitorización de calidad opcional) |
| AI Runtime Governance | Genie consulta con la identidad del usuario; Unity AI Gateway para modelos y agentes |

## Nivel 3 · Project Governance as Code

| Artefacto | Tabla | Quién escribe |
|---|---|---|
| source_manifest | `gobierno.source_manifest` | CSV del repo |
| processing_config | `gobierno.processing_config` | CSV del repo |
| reference_values | `gobierno.reference_values` | CSV del repo |
| review_queue | `gobierno.review_queue` | `proponer_clasificacion.py` |
| review_decisions | `gobierno.review_decisions` | el steward (INSERT) |
| validation_results | `gobierno.validation_results` | `validaciones.py` |
| acceptance_checks | `gobierno.acceptance_checks` | `aceptacion.py` + firma del owner |
| processing_runs | `gobierno.processing_runs` | `preflight.py` y `cierre.py` |
| deployment_assets | `gobierno.deployment_assets` | `registrar_despliegue.py` (CI) |

## Nivel 4 · Consumption

`consumo.metricas_ventas` (metric view), `consumo.v_ventas`, `v_clientes`,
`v_entregas`, `consumo.clientes_contacto`; Genie (`src/consumo/genie_instrucciones.md`);
dashboards y Power BI conectados al esquema `consumo`.

## Correspondencia con DAMA-DMBOK

Los cuatro niveles son la forma de **implementar** el gobierno; DAMA-DMBOK2 es
la forma de **comprobar que no falta nada**. Cada política de
`gobierno/politicas.csv` declara su `area_dama` y la CI (`verificar_gobierno.py`)
falla si una política apunta a un área inexistente o si alguna de las 11 áreas
de `gobierno/dama_areas.csv` se queda sin política.

| Área DAMA | Dónde se trabaja | Políticas |
|---|---|---|
| Gobierno de datos (centro de la rueda) | Secciones 02, 04, 08, 10, 12 | POL-09 a POL-11 |
| Arquitectura de datos | Secciones 01, 03, 04 | POL-13 |
| Modelado y diseño | Secciones 01, 07 | POL-16 |
| Almacenamiento y operaciones | Sección 13 | POL-07, POL-08 |
| Seguridad | Secciones 03, 08, 09 | POL-02 a POL-05 |
| Integración e interoperabilidad | Sección 05 | POL-17 |
| Gestión documental y de contenidos | Capítulo extra | POL-15 |
| Datos de referencia y maestros | Secciones 06, 07 (ejercicio) | POL-14 |
| Data warehousing y BI | Secciones 07, 11 | POL-12 |
| Metadatos | Secciones 02, 08, 10 | POL-01 |
| Calidad de datos | Secciones 06, 10 | POL-06 |

Ver también `docs/documental.md` (capítulo extra).
