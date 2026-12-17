#!/usr/bin/env python3
"""Registra en gobierno.deployment_assets que recursos publico un despliegue.

Lo ejecutan los workflows justo despues de `databricks bundle deploy`:

    databricks bundle summary -t prod -o json > resumen.json
    python scripts/registrar_despliegue.py resumen.json prod olist_prod <git_sha>

Responde, meses despues, a la pregunta de auditoria: "que version del
codigo estaba en produccion el dia que el tablero mostro esa cifra".
Autenticacion: las variables DATABRICKS_HOST y DATABRICKS_TOKEN del entorno.
"""
from __future__ import annotations

import json
import sys

from databricks.sdk import WorkspaceClient

ALMACEN = 'Serverless Starter Warehouse'


def filas_desde_resumen(resumen: dict) -> list[tuple[str, str, str, str, str]]:
    """(tipo, clave, id, nombre, url) de cada recurso del bundle. Funcion pura."""
    filas = []
    for tipo, recursos in (resumen.get('resources') or {}).items():
        for clave, recurso in (recursos or {}).items():
            filas.append((tipo, clave, str(recurso.get('id', '')),
                          recurso.get('name') or recurso.get('display_name') or clave,
                          recurso.get('url', '')))
    return filas


def literal(valor: str) -> str:
    return "'" + str(valor).replace("'", "''") + "'"


def main(ruta_resumen: str, target: str, catalogo: str, git_sha: str) -> int:
    with open(ruta_resumen, encoding='utf-8') as f:
        filas = filas_desde_resumen(json.load(f))

    w = WorkspaceClient()
    almacen = next(a for a in w.warehouses.list() if a.name == ALMACEN)
    valores = ',\n'.join(
        f"(current_timestamp(), {literal(target)}, {literal(git_sha)}, current_user(), "
        f"{literal(t)}, {literal(c)}, {literal(i)}, {literal(n)}, {literal(u)})"
        for t, c, i, n, u in filas)
    sentencia = f'INSERT INTO {catalogo}.gobierno.deployment_assets VALUES\n{valores}'

    respuesta = w.statement_execution.execute_statement(
        statement=sentencia, warehouse_id=almacen.id, wait_timeout='50s')
    estado = respuesta.status.state.value
    print(f'{len(filas)} recursos registrados en {catalogo}.gobierno.deployment_assets ({estado})')
    return 0 if estado == 'SUCCEEDED' else 1


if __name__ == '__main__':
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
