#!/usr/bin/env python3
"""Puerta 4 de la CI: el gobierno del proyecto esta completo y es coherente.

Se ejecuta sin conexion a Databricks, en segundos, sobre el repositorio:

    python scripts/verificar_gobierno.py

Comprueba:
  - el contrato (src/comun/contrato.py: revisar_contrato);
  - que cada definicion de silver y gold declara su grano en el COMMENT;
  - que los valores de 01_etiquetas_gobernadas.sql coinciden con el contrato;
  - que la historia SCD2 esta protegida contra el refresco completo (POL-07);
  - que gold no selecciona columnas prohibidas (POL-03);
  - que cada politica de gobierno/politicas.csv apunta a un archivo que existe;
  - que cada politica declara su area DAMA-DMBOK y que las 11 areas tienen
    al menos una politica (gobierno/dama_areas.csv).

La logica vive en funciones puras (revisar_*); main() solo lee archivos e
imprime. tests/test_gobierno.py las prueba con datos en memoria.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'src' / 'comun'))

import contrato as ctr  # noqa: E402

COLUMNAS_PROHIBIDAS_GOLD = ('direccion', 'fecha_nacimiento', 'comentario', 'titulo_comentario')
_PATRON_BLOQUE = re.compile(
    r'CREATE\s+OR\s+REFRESH\s+(?:MATERIALIZED\s+VIEW|STREAMING\s+TABLE)\s+(\w+\.\w+)(.*?)(?=CREATE\s+OR\s+REFRESH|CREATE\s+FLOW|\Z)',
    re.IGNORECASE | re.DOTALL)


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def revisar_granos(textos_sql: dict[str, str]) -> list[str]:
    """Cada tabla de silver y gold declara 'Grano:' en su COMMENT."""
    fallos = []
    for archivo, texto in textos_sql.items():
        for tabla, cuerpo in _PATRON_BLOQUE.findall(texto):
            comentario = re.search(r"COMMENT\s+'([^']*)'", cuerpo, re.IGNORECASE)
            if not comentario:
                fallos.append(f'{tabla}: sin COMMENT ({archivo})')
            elif 'grano' not in comentario.group(1).lower():
                fallos.append(f'{tabla}: el COMMENT no declara el grano ({archivo})')
    return fallos


def revisar_etiquetas_sql(texto_sql: str, contrato: dict) -> list[str]:
    """SET VALUES de cada etiqueta gobernada == seccion etiquetas del contrato."""
    fallos = []
    declaradas = {
        nombre: {v.strip().strip("'") for v in valores.split(',')}
        for nombre, valores in re.findall(r'ALTER\s+GOVERNED\s+TAG\s+(\w+)\s+SET\s+VALUES\s*\(([^)]*)\)',
                                          texto_sql, re.IGNORECASE)
    }
    for etiqueta, valores in contrato.get('etiquetas', {}).items():
        if etiqueta not in declaradas:
            fallos.append(f'etiqueta {etiqueta}: no se crea en 01_etiquetas_gobernadas.sql')
        elif declaradas[etiqueta] != set(valores):
            fallos.append(f'etiqueta {etiqueta}: valores distintos en SQL {sorted(declaradas[etiqueta])} '
                          f'y en el contrato {sorted(valores)}')
    return fallos


def revisar_proteccion_scd2(texto_sql: str) -> list[str]:
    if "'pipelines.reset.allowed' = 'false'" not in texto_sql:
        return ['silver.sellers_historia: falta pipelines.reset.allowed = false (POL-07)']
    return []


def revisar_minimizacion(textos_gold: dict[str, str]) -> list[str]:
    fallos = []
    for archivo, texto in textos_gold.items():
        sin_comentarios = re.sub(r'--[^\n]*', '', texto)
        for columna in COLUMNAS_PROHIBIDAS_GOLD:
            if re.search(rf'\b{columna}\b', sin_comentarios, re.IGNORECASE):
                fallos.append(f'{archivo}: gold selecciona {columna} (POL-03)')
    return fallos


def revisar_politicas(politicas: list[dict], existe) -> list[str]:
    fallos = []
    for p in politicas:
        if not existe(p['archivo']):
            fallos.append(f"{p['politica_id']}: el archivo {p['archivo']} no existe")
    return fallos


def revisar_dama(politicas: list[dict], areas: list[dict]) -> list[str]:
    """Cada politica pertenece a un area DAMA valida y ninguna area queda sin politica."""
    codigos = {a['codigo'] for a in areas}
    fallos = []
    for p in politicas:
        area = p.get('area_dama', '')
        if area not in codigos:
            fallos.append(f"{p['politica_id']}: area_dama '{area}' no esta en gobierno/dama_areas.csv")
    cubiertas = {p.get('area_dama') for p in politicas}
    for codigo in sorted(codigos - cubiertas):
        fallos.append(f'area DAMA {codigo}: ninguna politica la implementa')
    return fallos


def main() -> int:
    contrato = ctr.cargar(RAIZ / 'gobierno' / 'contrato_gobierno.yml')
    config = {f['clave']: f['valor'] for f in leer_csv(RAIZ / 'gobierno' / 'processing_config.csv')}
    pipeline = RAIZ / 'src' / 'pipeline'
    textos = {str(p.relative_to(RAIZ)): p.read_text(encoding='utf-8')
              for p in sorted(pipeline.rglob('*.sql')) if p.parts[-2] in ('silver', 'gold')}
    textos_gold = {k: v for k, v in textos.items() if '/gold/' in k.replace('\\', '/')}

    fallos = []
    fallos += ctr.revisar_contrato(contrato, ctr.tablas_definidas_en_sql(pipeline),
                                   leer_csv(RAIZ / 'gobierno' / 'cde.csv'),
                                   set(config['pii_prohibida_en_gold'].split('|')))
    fallos += revisar_granos(textos)
    fallos += revisar_etiquetas_sql(
        (RAIZ / 'src' / 'gobierno' / '01_etiquetas_gobernadas.sql').read_text(encoding='utf-8'), contrato)
    fallos += revisar_proteccion_scd2(
        (pipeline / 'silver' / '17_sellers_historia.sql').read_text(encoding='utf-8'))
    fallos += revisar_minimizacion(textos_gold)
    politicas = leer_csv(RAIZ / 'gobierno' / 'politicas.csv')
    fallos += revisar_politicas(politicas, lambda ruta: (RAIZ / ruta).exists())
    fallos += revisar_dama(politicas, leer_csv(RAIZ / 'gobierno' / 'dama_areas.csv'))

    if fallos:
        print('GOBIERNO INCOMPLETO')
        for fallo in fallos:
            print(f'  - {fallo}')
        return 1
    print(f"Gobierno correcto: {len(contrato['tablas'])} tablas en el contrato, "
          f'{len(textos)} definiciones de silver y gold revisadas, '
          f'{len(politicas)} politicas en las 11 areas DAMA')
    return 0


if __name__ == '__main__':
    sys.exit(main())
