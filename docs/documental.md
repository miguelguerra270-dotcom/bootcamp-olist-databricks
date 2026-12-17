# Gestión documental y de contenidos (capítulo extra)

Área DAMA-DMBOK: **Gestión documental y de contenidos**. Política: **POL-15**.

Los datos tabulares tienen tablas; los documentos (contratos, políticas,
manuales, plantillas, actas) tienen **archivos**. En Databricks los archivos
viven en un **volumen** de Unity Catalog y lo que se sabe de ellos vive en
tablas: así un PDF tiene owner, sensibilidad, retención, estado y linaje como
cualquier tabla.

## Piezas

| Pieza | Archivo |
|---|---|
| Volumen | `landing.documentos` (`scripts/01_crear_estructura.sql`) |
| Configuración | `gobierno/tipos_documentales.csv` → `gobierno.tipos_documentales` |
| Catálogo | `src/documental/01_tablas_documentales.sql` → `gobierno.catalogo_documental`, `gobierno.contenido_documental` |
| Registro y estados | `src/documental/02_registrar_documentos.sql` |
| Extracción de texto | `src/documental/extraer_texto.py` |
| Consumo | `src/documental/03_vistas_documentales.sql` → `consumo.v_documentos_vigentes`, `gobierno.v_resumen_documental` |
| Job DAB | `resources/olist_documental.job.yml` (disparo por llegada de archivos) |
| Datos de práctica | `datos/documentos/` (`scripts/generar_documentos.py`), subida con `scripts/subir_documentos.sh` |

## Convención de nombres

```
<tipo>__<entidad>-<identificador>__<aaaammdd>__v<nn>.<extension>
contrato__vendedor-3442f895__20180901__v01.pdf
```

Minúsculas, sin espacios ni tildes; doble guion bajo separa las partes. La
fecha es la del documento (firma, publicación), no la de subida.

## Formatos

| Formato | Uso | Extracción |
|---|---|---|
| PDF | Documento final, firmado o publicado (formato de archivo) | `pypdf`; opcional `ai_parse_document` |
| DOCX | Documento editable: plantillas, borradores, manuales | `python-docx`; opcional `ai_parse_document` |
| MD | Políticas versionadas como texto, revisables en un pull request | lectura directa |

## Estados (precedencia)

RECHAZADO → DUPLICADO → EXPURGAR → REEMPLAZADO → VIGENTE; RETIRADO si el
archivo desaparece del volumen. Con los 13 documentos de práctica:
9 VIGENTE, 1 DUPLICADO, 1 EXPURGAR, 1 REEMPLAZADO, 1 RECHAZADO.
