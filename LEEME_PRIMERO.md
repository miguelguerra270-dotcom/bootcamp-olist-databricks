# Bootcamp Databricks · Olist — cómo armar el paquete completo

El bootcamp se entrega en **cuatro archivos**. Descárgalos todos en la misma carpeta.

| # | Archivo | Contenido | Tamaño aprox. |
|---|---|---|---|
| 1 | `1_Bootcamp_Olist_Codigo_y_Guia.zip` | Guía, anexo, repositorio DAB completo, datos sintéticos (CRM, lotes de vendedores y 13 documentos) | 8 MB |
| 2 | `2_Datos_Olist_parte1.zip` | `olist_geolocation_dataset.csv`, `olist_customers_dataset.csv` | 20 MB |
| 3 | `3_Datos_Olist_parte2.zip` | Los otros 7 CSV de Olist | 24 MB |
| 4 | `LEEME_PRIMERO.md` | Este archivo | — |

## Armar

Descomprime los tres zip **en la misma carpeta**. Los tres crean la carpeta
`bootcamp-olist-databricks/` y se combinan solos: los CSV de Olist quedan en
`bootcamp-olist-databricks/datos/olist/`.

```bash
unzip 1_Bootcamp_Olist_Codigo_y_Guia.zip
unzip 2_Datos_Olist_parte1.zip
unzip 3_Datos_Olist_parte2.zip
```

En Windows: clic derecho → *Extraer todo* sobre cada zip, eligiendo la misma carpeta
de destino y aceptando combinar carpetas.

## Comprobar que está completo

```
bootcamp-olist-databricks/
  Bootcamp Databricks - Olist.html          <- la guía (abrir en el navegador)
  Anexo_Codigo_Completo_Bootcamp_Olist.html <- todo el código, archivo por archivo
  datos/olist/      9 CSV  (99 441 pedidos, 1 000 163 coordenadas...)
  datos/crm/        clientes_crm.csv (96 096 personas, datos ficticios)
  datos/simulacion/ sellers_cambios_lote_01.csv y _lote_02.csv
  datos/documentos/ 13 documentos PDF, DOCX y MD (capitulo extra)
  databricks.yml  dab/  resources/  src/  gobierno/  scripts/  tests/  docs/
```

```bash
cd bootcamp-olist-databricks
pip install -r requirements-dev.txt
python scripts/dab.py verificar        # Estructura DAB correcta: 11 fuentes...
pytest -q                              # 34 passed
python scripts/verificar_gobierno.py   # 17 politicas en las 11 areas DAMA
ls datos/olist | wc -l                 # 9
```

## Qué necesitas además (no se descarga aquí)

| Qué | Dónde | Para qué |
|---|---|---|
| Cuenta Databricks Free Edition | <https://login.databricks.com/?dbx_source=docs&intent=CE_SIGN_UP> | El workspace con Unity Catalog, Genie y pipelines |
| Databricks CLI 1.3 o posterior | `winget install Databricks.DatabricksCLI` / `brew install databricks/tap/databricks` | Desplegar el proyecto con DAB (Declarative Automation Bundles) |
| Python 3.11 y Git | python.org, git-scm.com | Herramienta DAB, pruebas y CI |
| Cuenta de GitHub | github.com | Integración continua (Sección 12) |

## Registro en Free Edition: tres avisos

1. Regístrate en una **ventana de incógnito** y con un **correo personal**. Con el correo
   del centro educativo puedes acabar en una cuenta institucional
   (`accounts....databricks.com/one`, pantalla *How can I help you?*) que dice
   *"You are not a member of any workspaces"*: esa cuenta no sirve para el bootcamp.
2. Sabrás que llegaste bien porque el logo dice **Free Edition**, la dirección tiene la forma
   `https://dbc-xxxxxxxx-xxxx.cloud.databricks.com` y la barra lateral muestra
   **Catalog**, **SQL Editor** y **Jobs & Pipelines**.
3. Tu **host** es solo la parte hasta `.com`, sin los parámetros que van detrás del `?`.

## Empezar

Abre `Bootcamp Databricks - Olist.html` y sigue la sección **Antes de empezar**.
El orden que no falla: grupos → `scripts/01_crear_estructura.sql` →
`python scripts/dab.py verificar` → `scripts/subir_landing.sh` →
`databricks bundle deploy` → job `olist_gobierno` → job `olist_carga_diaria`.

Los datos de Olist son el *Brazilian E-Commerce Public Dataset by Olist*
(Kaggle, licencia CC BY-NC-SA 4.0). El CRM, los lotes de vendedores y los documentos son
sintéticos: ningún dato corresponde a una persona real.
