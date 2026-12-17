#!/usr/bin/env bash
# ============================================================
# Capitulo extra · Gestion documental
# Sube los 13 documentos sinteticos de datos/documentos/ al volumen
# landing.documentos. Si el job olist_documental esta desplegado y su
# disparador por llegada de archivos activo, se ejecuta solo.
#
#   ./scripts/subir_documentos.sh olist_dev
# ============================================================
set -euo pipefail
CATALOGO="${1:-olist_dev}"
DESTINO="dbfs:/Volumes/${CATALOGO}/landing/documentos"

databricks fs cp -r datos/documentos "${DESTINO}" --overwrite
databricks fs ls -l "${DESTINO}"
echo "Volumen documental de ${CATALOGO} listo."
