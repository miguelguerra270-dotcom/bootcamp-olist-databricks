# DAB · cómo se construye el proyecto

**DAB** son los **Declarative Automation Bundles**, la herramienta oficial de
Databricks para desplegar proyectos como código (hasta marzo de 2026 se llamaban
*Databricks Asset Bundles*; las dos formas se abrevian DAB). Sobre esa herramienta,
el bootcamp fija cinco pilares: dónde va cada archivo, qué se genera, qué se revisa
y cómo llega a producción.

## Los cinco pilares

| Pilar | Regla | Dónde vive | Quién lo comprueba |
|---|---|---|---|
| 1 · Estructura estandarizada | Un repositorio, carpetas fijas, código en `.sql`/`.py`, ningún notebook suelto | `dab/`, `src/pipeline/{bronze,silver,gold}`, `src/gobierno`... | `scripts/dab.py verificar` (puerta 2) |
| 2 · Orquestación declarativa | Todo recurso (pipeline, job, permisos, entornos) se declara en YAML | `databricks.yml`, `resources/*.yml` | `databricks bundle validate` (puerta 3) |
| 3 · Pipelines desde plantillas | Ninguna tabla de bronze se escribe a mano: se declara y se genera | `dab/fuentes.yml`, `dab/plantillas/`, `scripts/dab.py` | `dab.py verificar`: lo generado = lo versionado |
| 4 · Despliegue automatizado | Ramas y targets `dev` → `ci` → `prod`; producción solo desde `main` | `targets` del bundle, `.github/workflows/` | Las cuatro puertas y `deployment_assets` |
| 5 · Gobierno integrado en el paquete | Políticas, etiquetas, contrato y evidencia viajan con el código | `gobierno/`, `src/gobierno/`, `permissions` del bundle | `verificar_gobierno.py` y `validaciones.py` |

## Estructura

```
bootcamp-olist-databricks/
  databricks.yml            pilar 2: el archivo que orquesta todo
  resources/                pilar 2: <nombre>.pipeline.yml, <nombre>.job.yml
  dab/
    fuentes.yml             pilar 3: definicion declarativa de las 11 fuentes
    plantillas/             pilar 3: plantilla de la streaming table de bronze
  src/
    pipeline/bronze/        GENERADO desde dab/fuentes.yml
    pipeline/silver/        escrito a mano, un archivo por tabla
    pipeline/gold/          escrito a mano, un archivo por tabla
    gobierno/ calidad/ consumo/ descubrimiento/ comun/
  gobierno/                 pilar 5: marco de gobierno (Nivel 1)
  scripts/dab.py            la herramienta DAB
  .github/workflows/        pilar 4
```

## El ciclo de una fuente nueva

```bash
git checkout -b feat/fuente-devoluciones
python scripts/dab.py nueva-fuente --tabla devoluciones --carpeta olist/devoluciones \
  --archivo devoluciones.csv --columnas order_id,motivo,fecha_devolucion --clave order_id \
  --grano "una fila por devolucion" --origen "Olist / ERP" --dominio comercial \
  --owner gerencia_comercial --steward gobierno_comercial --sensibilidad interno --filas 1200
databricks bundle deploy -t dev && databricks bundle run olist_medallion -t dev
git add . && git commit -m "feat: fuente devoluciones" && git push
# pull request -> cuatro puertas -> merge -> produccion.yml despliega
```

Una sola orden escribe tres cosas coherentes entre sí: la entrada en
`dab/fuentes.yml`, la fila en `gobierno/source_manifest.csv` y el SQL de bronze.
El pipeline la incorpora solo, porque su `glob` incluye `src/pipeline/**`.

## Tres formas de crear un bundle (todas producen la misma estructura)

| Forma | Cuándo |
|---|---|
| `databricks bundle init default-minimal` (CLI) | Empezar un proyecto desde cero en local |
| Workspace: Git folder → **Create → Bundle** | Empezar sin instalar nada; editar y desplegar desde la interfaz |
| `databricks bundle generate pipeline/job/dashboard --existing-id` | Adoptar en el bundle algo creado en la interfaz |

## Reglas que no se negocian

1. Nada se crea a mano en `prod`. Si no está en el bundle, no existe.
2. Ningún archivo de `src/pipeline/bronze/` se edita a mano.
3. Ningún `.ipynb`: los cuadernos son `.py` en formato *Databricks notebook source*.
4. Cada recurso en su archivo, `<nombre>.job.yml` o `<nombre>.pipeline.yml`.
5. Todo cambio entra por pull request y pasa las cuatro puertas.
