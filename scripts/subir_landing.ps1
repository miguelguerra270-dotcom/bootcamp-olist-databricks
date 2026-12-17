# ============================================================
# Version PowerShell de subir_landing.sh (Windows).
#   .\scripts\subir_landing.ps1 -Catalogo olist_dev
#
# Requisitos: los 9 CSV de Olist en datos\olist (zips 2 y 3) y el
# volumen landing.archivos creado por scripts\01_crear_estructura.sql.
# ============================================================
param([string]$Catalogo = "olist_dev")
$ErrorActionPreference = "Stop"
$Destino = "dbfs:/Volumes/$Catalogo/landing/archivos"

# databricks.exe es un programa externo: PowerShell no se detiene solo
# si falla. Cada llamada pasa por aqui y se comprueba su codigo de salida.
function Invoke-Databricks {
  & databricks @args
  if ($LASTEXITCODE -ne 0) { throw "Fallo: databricks $($args -join ' ')" }
}

$Olist = [ordered]@{
  "orders"               = "olist_orders_dataset.csv"
  "order_items"          = "olist_order_items_dataset.csv"
  "order_payments"       = "olist_order_payments_dataset.csv"
  "order_reviews"        = "olist_order_reviews_dataset.csv"
  "customers"            = "olist_customers_dataset.csv"
  "products"             = "olist_products_dataset.csv"
  "sellers"              = "olist_sellers_dataset.csv"
  "geolocation"          = "olist_geolocation_dataset.csv"
  "category_translation" = "product_category_name_translation.csv"
}

# origen local -> carpeta de destino en la landing
$Archivos = [ordered]@{}
foreach ($carpeta in $Olist.Keys) { $Archivos["datos/olist/$($Olist[$carpeta])"] = "olist/$carpeta" }
$Archivos["datos/crm/clientes_crm.csv"] = "crm/clientes"
$Archivos["datos/simulacion/sellers_cambios_lote_01.csv"] = "simulacion/sellers_cambios"

# 1. Antes de subir nada: que esten todos los archivos locales
$Faltan = @($Archivos.Keys | Where-Object { -not (Test-Path $_) })
if ($Faltan.Count -gt 0) {
  Write-Host "Faltan archivos locales:" -ForegroundColor Red
  $Faltan | ForEach-Object { Write-Host "  $_" }
  Write-Host "Descomprime 2_Datos_Olist_parte1.zip y 3_Datos_Olist_parte2.zip en la carpeta"
  Write-Host "que CONTIENE a bootcamp-olist-databricks (no dentro de ella)."
  exit 1
}

# 2. Crear cada carpeta (fs cp no crea carpetas en un volumen) y copiar
foreach ($origen in $Archivos.Keys) {
  $carpeta = "$Destino/$($Archivos[$origen])"
  Invoke-Databricks fs mkdir $carpeta
  Invoke-Databricks fs cp $origen "$carpeta/" --overwrite
}

Invoke-Databricks fs ls -l "$Destino/olist/orders/"
Write-Host "Landing de $Catalogo lista: $($Archivos.Count) archivos en $($Archivos.Count) carpetas." -ForegroundColor Green