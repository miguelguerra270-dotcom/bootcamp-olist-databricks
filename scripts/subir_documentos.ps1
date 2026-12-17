# ============================================================
# Version PowerShell de subir_documentos.sh (Windows).
#   .\scripts\subir_documentos.ps1 -Catalogo olist_dev
# ============================================================
param([string]$Catalogo = "olist_dev")
$ErrorActionPreference = "Stop"
$Destino = "dbfs:/Volumes/$Catalogo/landing/documentos"

databricks fs cp -r "datos/documentos" "$Destino" --overwrite
databricks fs ls -l "$Destino"
Write-Host "Volumen documental de $Catalogo listo."
