"""Contrato de gobierno: lectura, revision estatica y traduccion a SQL.

Lo usan dos consumidores con necesidades distintas:
  - scripts/verificar_gobierno.py (puerta 4 de la CI): ``revisar_contrato``
    y ``tablas_definidas_en_sql``, sin conexion a Databricks.
  - src/gobierno/aplicar_contrato.py (job): ``sentencias_contrato`` y
    ``sentencias_bronze``, que devuelven el SQL que se ejecuta.

Todas las funciones son puras: reciben datos y devuelven datos.
"""
from __future__ import annotations

import re
from pathlib import Path

ETIQUETAS_TABLA = ('dominio', 'sensibilidad', 'owner_negocio', 'steward')
ETIQUETAS_COLUMNA = ('pii', 'sensibilidad', 'cde', 'rls')
NIVEL_SENSIBILIDAD = {'publico': 0, 'interno': 1, 'confidencial': 2, 'restringido': 3}
ETIQUETA_CERTIFICACION = 'system.certification_status'

_PATRON_DEFINICION = re.compile(
    r'CREATE\s+OR\s+REFRESH\s+(?:MATERIALIZED\s+VIEW|STREAMING\s+TABLE)\s+(\w+\.\w+)',
    re.IGNORECASE)


def cargar(ruta: str | Path) -> dict:
    import yaml  # importado aqui: el job lo instala con %pip antes de usarlo
    with open(ruta, encoding='utf-8') as f:
        return yaml.safe_load(f)


def tablas_definidas_en_sql(directorio: str | Path) -> dict[str, str]:
    """{tabla: archivo} de cada CREATE OR REFRESH del pipeline."""
    tablas = {}
    for archivo in sorted(Path(directorio).rglob('*.sql')):
        for nombre in _PATRON_DEFINICION.findall(archivo.read_text(encoding='utf-8')):
            tablas[nombre.lower()] = str(archivo)
    return tablas


def revisar_contrato(contrato: dict, tablas_definidas: dict[str, str],
                     cdes: list[dict], pii_prohibida_en_gold: set[str]) -> list[str]:
    """Devuelve la lista de incumplimientos del contrato. Vacia = correcto."""
    fallos: list[str] = []
    permitidos = {k: set(v) for k, v in contrato.get('etiquetas', {}).items()}
    tablas = {k.lower(): v for k, v in contrato.get('tablas', {}).items()}

    # Regla 1: toda tabla de silver y gold tiene contrato
    for tabla in sorted(tablas_definidas):
        if tabla.split('.')[0] in ('silver', 'gold') and tabla not in tablas:
            fallos.append(f'{tabla}: definida en el pipeline pero ausente del contrato')

    for tabla, cfg in tablas.items():
        cfg = cfg or {}
        esquema = tabla.split('.')[0]

        # Regla 2: etiquetas de tabla obligatorias y con valores permitidos
        for etiqueta in ETIQUETAS_TABLA:
            valor = cfg.get(etiqueta)
            if valor is None:
                fallos.append(f'{tabla}: falta la etiqueta de tabla {etiqueta}')
            elif etiqueta in permitidos and valor not in permitidos[etiqueta]:
                fallos.append(f'{tabla}: {etiqueta}={valor} no es un valor permitido')

        nivel_tabla = NIVEL_SENSIBILIDAD.get(cfg.get('sensibilidad'), -1)
        for columna, ccfg in (cfg.get('columnas') or {}).items():
            ccfg = ccfg or {}
            for etiqueta in ETIQUETAS_COLUMNA:
                valor = ccfg.get(etiqueta)
                if valor is not None and etiqueta in permitidos and valor not in permitidos[etiqueta]:
                    fallos.append(f'{tabla}.{columna}: {etiqueta}={valor} no es un valor permitido')

            pii = ccfg.get('pii')
            # Regla 3: una columna personal exige tabla confidencial o mas
            if pii and nivel_tabla < NIVEL_SENSIBILIDAD['confidencial']:
                fallos.append(f'{tabla}.{columna}: pii={pii} en una tabla {cfg.get("sensibilidad")}')
            # Regla 4: minimizacion en gold
            if pii and esquema == 'gold' and pii in pii_prohibida_en_gold:
                fallos.append(f'{tabla}.{columna}: pii={pii} prohibida en gold (POL-03)')
            if not ccfg.get('descripcion'):
                fallos.append(f'{tabla}.{columna}: columna sin descripcion')

    # Regla 5: cada CDE esta marcado en su columna
    for cde in cdes:
        tabla, columna = cde['tabla'].lower(), cde['columna']
        ccfg = ((tablas.get(tabla) or {}).get('columnas') or {}).get(columna) or {}
        if ccfg.get('cde') != 'si':
            fallos.append(f"{cde['cde_id']}: {tabla}.{columna} no tiene cde: si en el contrato")

    return fallos


def tipo_alter(table_type: str) -> str:
    """Traduce information_schema.tables.table_type a la palabra del ALTER."""
    return {
        'MATERIALIZED_VIEW': 'MATERIALIZED VIEW',
        'STREAMING_TABLE': 'STREAMING TABLE',
        'VIEW': 'VIEW',
        'METRIC_VIEW': 'VIEW',
    }.get(table_type.upper(), 'TABLE')


def _literal(texto: str) -> str:
    return "'" + str(texto).replace('\\', '\\\\').replace("'", "\\'") + "'"


def _tags(pares: dict[str, str]) -> str:
    return ', '.join(f'{_literal(k)} = {_literal(v)}' for k, v in pares.items())


def sentencias_contrato(contrato: dict, tipos: dict[str, str]) -> tuple[list[str], list[str]]:
    """SQL para aplicar etiquetas y descripciones del contrato.

    ``tipos``: {esquema.tabla: table_type} de las tablas que existen.
    Devuelve (sentencias, tablas_ausentes). Una tabla del contrato que aun no
    existe no es un error aqui: lo detecta la validacion.
    """
    sentencias, ausentes = [], []
    for tabla, cfg in (contrato.get('tablas') or {}).items():
        cfg = cfg or {}
        tabla = tabla.lower()
        if tabla not in tipos:
            ausentes.append(tabla)
            continue
        alter = f'ALTER {tipo_alter(tipos[tabla])} {tabla}'
        etiquetas = {e: cfg[e] for e in ETIQUETAS_TABLA if cfg.get(e)}
        if etiquetas:
            sentencias.append(f'{alter} SET TAGS ({_tags(etiquetas)})')
        for columna, ccfg in (cfg.get('columnas') or {}).items():
            ccfg = ccfg or {}
            col = f'`{columna}`'
            if ccfg.get('descripcion'):
                sentencias.append(f"{alter} ALTER COLUMN {col} COMMENT {_literal(ccfg['descripcion'])}")
            etiquetas_col = {e: str(ccfg[e]) for e in ETIQUETAS_COLUMNA if ccfg.get(e) is not None}
            if etiquetas_col:
                sentencias.append(f'{alter} ALTER COLUMN {col} SET TAGS ({_tags(etiquetas_col)})')
    return sentencias, ausentes


def sentencias_bronze(manifiesto: list[dict], tipos: dict[str, str]) -> list[str]:
    """Etiquetas de tabla de bronze a partir de gobierno/source_manifest.csv."""
    sentencias = []
    for fila in manifiesto:
        tabla = fila['tabla_bronze'].lower()
        if tabla not in tipos:
            continue
        etiquetas = {e: fila[e] for e in ETIQUETAS_TABLA if fila.get(e)}
        sentencias.append(f'ALTER {tipo_alter(tipos[tabla])} {tabla} SET TAGS ({_tags(etiquetas)})')
    return sentencias


def sentencia_certificacion(tabla: str, table_type: str, certificar: bool) -> str:
    """Marca o desmarca una tabla como certificada (etiqueta de sistema)."""
    alter = f'ALTER {tipo_alter(table_type)} {tabla.lower()}'
    if certificar:
        return f"{alter} SET TAGS ({_literal(ETIQUETA_CERTIFICACION)} = 'certified')"
    return f'{alter} UNSET TAGS ({_literal(ETIQUETA_CERTIFICACION)})'
