#!/usr/bin/env python3
"""Herramienta del proyecto DAB del bootcamp.

DAB = Declarative Automation Bundles (antes Databricks Asset Bundles), la
herramienta oficial de Databricks para desplegar proyectos como codigo. Este
script automatiza los dos pilares del proyecto que el CLI de Databricks no
cubre solo:

  Pilar 1 · Estructura estandarizada  -> `verificar` comprueba el arbol
  Pilar 3 · Pipelines desde plantillas -> `nueva-fuente` y `generar`

Uso:

    python scripts/dab.py generar
    python scripts/dab.py verificar
    python scripts/dab.py nueva-fuente --tabla devoluciones \\
        --carpeta olist/devoluciones --archivo devoluciones.csv \\
        --columnas order_id,motivo,fecha_devolucion --clave order_id \\
        --grano "una fila por devolucion" --origen "Olist / ERP" \\
        --dominio comercial --owner gerencia_comercial \\
        --steward gobierno_comercial --sensibilidad interno --filas 1200

La logica vive en funciones puras (renderizar, revisar_*); main() solo lee
archivos, escribe e imprime. tests/test_dab.py las prueba sin Databricks.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DEFINICION = RAIZ / 'dab' / 'fuentes.yml'
PLANTILLA = RAIZ / 'dab' / 'plantillas' / 'bronze_fuente.sql.tmpl'
BRONZE = RAIZ / 'src' / 'pipeline' / 'bronze'
MANIFIESTO = RAIZ / 'gobierno' / 'source_manifest.csv'

# Pilar 1 · la estructura que todo proyecto DAB respeta
CARPETAS_RAIZ = {'dab', 'resources', 'src', 'gobierno', 'scripts', 'tests', 'docs',
                 'datos', 'img', 'artefactos', '.github', '.databricks', '.git', '.venv'}
CARPETAS_SRC = {'pipeline', 'gobierno', 'calidad', 'consumo', 'descubrimiento', 'documental', 'comun'}
CAPAS_PIPELINE = {'bronze', 'silver', 'gold'}
PATRON_RECURSO = re.compile(r'^[a-z0-9_]+\.(job|pipeline)\.yml$')
CLAVES_OBLIGATORIAS = ('tabla', 'origen', 'archivo', 'carpeta', 'grano', 'clave', 'columnas')
_IDENT = re.compile(r'^[a-z][a-z0-9_]*$')


def cargar_definicion(ruta: Path = DEFINICION) -> dict:
    import yaml
    with open(ruta, encoding='utf-8') as f:
        return yaml.safe_load(f)


def nombre_archivo(indice: int, tabla: str) -> str:
    return f'{indice:02d}_{tabla}.sql'


def renderizar(fuente: dict, plantilla: str) -> str:
    """SQL de la streaming table de bronze para una fuente. Funcion pura."""
    opciones = ''
    if fuente.get('multilinea'):
        opciones += "  multiLine => TRUE,\n  escape => '\"',\n"
    if fuente.get('separador'):
        opciones += f"  sep => '{fuente['separador']}',\n"
    propiedades = ",\n  'pipelines.reset.allowed' = 'false'" if fuente.get('proteger_historia') else ''
    valores = {
        'tabla': fuente['tabla'],
        'origen': fuente['origen'],
        'archivo': fuente['archivo'],
        'carpeta': fuente['carpeta'],
        'grano': fuente['grano'],
        'expectativa': ' AND '.join(f'{c} IS NOT NULL' for c in fuente['clave']),
        'esquema': ', '.join(f'{c} STRING' for c in fuente['columnas']),
        'opciones_extra': opciones,
        'propiedades_extra': propiedades,
    }
    sql = plantilla
    for clave, valor in valores.items():
        sql = sql.replace('{{' + clave + '}}', valor)
    pendientes = re.findall(r'\{\{(\w+)\}\}', sql)
    if pendientes:
        raise ValueError(f'Marcadores sin valor en la plantilla: {pendientes}')
    return sql


def archivos_esperados(definicion: dict, plantilla: str) -> dict[str, str]:
    return {nombre_archivo(i, f['tabla']): renderizar(f, plantilla)
            for i, f in enumerate(definicion['fuentes'], start=1)}


def revisar_definicion(definicion: dict, manifiesto: list[dict]) -> list[str]:
    """Coherencia de dab/fuentes.yml y con gobierno/source_manifest.csv."""
    fallos = []
    vistas = set()
    por_tabla = {f['tabla_bronze']: f for f in manifiesto}
    for f in definicion.get('fuentes', []):
        tabla = f.get('tabla', '?')
        faltan = [c for c in CLAVES_OBLIGATORIAS if not f.get(c)]
        if faltan:
            fallos.append(f'{tabla}: faltan claves {faltan}')
            continue
        if not _IDENT.match(tabla):
            fallos.append(f'{tabla}: nombre no valido (minusculas, digitos y _)')
        if tabla in vistas:
            fallos.append(f'{tabla}: definida dos veces')
        vistas.add(tabla)
        for c in f['columnas']:
            if not _IDENT.match(c):
                fallos.append(f'{tabla}.{c}: nombre de columna no valido')
        for c in f['clave']:
            if c not in f['columnas']:
                fallos.append(f'{tabla}: la clave {c} no esta entre las columnas')
        fila = por_tabla.get(f'bronze.{tabla}')
        if not fila:
            fallos.append(f'{tabla}: sin fila en gobierno/source_manifest.csv')
            continue
        if fila['ruta_landing'] != f['carpeta']:
            fallos.append(f"{tabla}: carpeta {f['carpeta']} distinta del manifiesto ({fila['ruta_landing']})")
        if fila['archivo'] != f['archivo']:
            fallos.append(f"{tabla}: archivo {f['archivo']} distinto del manifiesto ({fila['archivo']})")
    for tabla_bronze in por_tabla:
        if tabla_bronze.split('.', 1)[1] not in vistas:
            fallos.append(f'{tabla_bronze}: esta en el manifiesto pero no en dab/fuentes.yml')
    return fallos


def revisar_generados(esperados: dict[str, str], actuales: dict[str, str]) -> list[str]:
    """Lo que hay en src/pipeline/bronze es exactamente lo que genera la plantilla."""
    fallos = []
    for nombre in sorted(set(esperados) | set(actuales)):
        if nombre not in actuales:
            fallos.append(f'bronze/{nombre}: falta (ejecutar python scripts/dab.py generar)')
        elif nombre not in esperados:
            fallos.append(f'bronze/{nombre}: no sale de dab/fuentes.yml (archivo hecho a mano)')
        elif esperados[nombre] != actuales[nombre]:
            fallos.append(f'bronze/{nombre}: editado a mano; difiere de la plantilla')
    return fallos


def revisar_estructura(rutas: list[str], recursos: dict[str, str]) -> list[str]:
    """Pilar 1. `rutas`: archivos relativos a la raiz; `recursos`: {archivo: texto}."""
    fallos = []
    for ruta in rutas:
        partes = Path(ruta).parts
        if ruta.endswith('.ipynb'):
            fallos.append(f'{ruta}: notebook .ipynb; DAB exige codigo en archivos .py/.sql versionables')
        if len(partes) > 1 and partes[0] not in CARPETAS_RAIZ:
            fallos.append(f'{ruta}: carpeta raiz {partes[0]} fuera de la estructura DAB')
        if partes[0] == 'src' and len(partes) > 2 and partes[1] not in CARPETAS_SRC:
            fallos.append(f'{ruta}: src/{partes[1]} no es una carpeta DAB')
        if partes[:2] == ('src', 'pipeline'):
            if len(partes) < 4 or partes[2] not in CAPAS_PIPELINE:
                fallos.append(f'{ruta}: todo archivo del pipeline va en bronze/, silver/ o gold/')
            elif not ruta.endswith('.sql'):
                fallos.append(f'{ruta}: el pipeline solo contiene .sql')
        if partes[0] == 'resources' and not PATRON_RECURSO.match(partes[-1]):
            fallos.append(f'{ruta}: los recursos se llaman <nombre>.job.yml o <nombre>.pipeline.yml')
    existentes = set(rutas)
    for archivo, texto in recursos.items():
        for ref in re.findall(r'notebook_path:\s*\.\./(\S+)', texto):
            if ref not in existentes:
                fallos.append(f'{archivo}: notebook_path ../{ref} no existe')
        for ref in re.findall(r'(src/[\w/]+\.sql)', texto):
            if ref not in existentes:
                fallos.append(f'{archivo}: {ref} no existe')
    return fallos


# ---------------------------------------------------------------- E/S

def _leer_manifiesto() -> list[dict]:
    with open(MANIFIESTO, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def _archivos_repo() -> list[str]:
    ignorar = {'.git', '.venv', '.databricks', '__pycache__', '.pytest_cache', 'datos'}
    return sorted(str(p.relative_to(RAIZ)).replace('\\', '/') for p in RAIZ.rglob('*')
                  if p.is_file() and not ignorar & set(p.relative_to(RAIZ).parts))


def generar() -> int:
    definicion = cargar_definicion()
    esperados = archivos_esperados(definicion, PLANTILLA.read_text(encoding='utf-8'))
    for viejo in BRONZE.glob('*.sql'):
        if viejo.name not in esperados:
            viejo.unlink()
    for nombre, sql in esperados.items():
        (BRONZE / nombre).write_text(sql, encoding='utf-8')
    print(f'{len(esperados)} archivos de bronze generados desde dab/fuentes.yml')
    return 0


def verificar() -> int:
    definicion = cargar_definicion()
    plantilla = PLANTILLA.read_text(encoding='utf-8')
    actuales = {p.name: p.read_text(encoding='utf-8') for p in BRONZE.glob('*.sql')}
    recursos = {str(p.relative_to(RAIZ)): p.read_text(encoding='utf-8')
                for p in (RAIZ / 'resources').glob('*.yml')}
    fallos = (revisar_definicion(definicion, _leer_manifiesto())
              + revisar_generados(archivos_esperados(definicion, plantilla), actuales)
              + revisar_estructura(_archivos_repo(), recursos))
    if fallos:
        print('ESTRUCTURA DAB INCORRECTA')
        for fallo in fallos:
            print(f'  - {fallo}')
        return 1
    print(f"Estructura DAB correcta: {len(definicion['fuentes'])} fuentes, "
          f'{len(actuales)} archivos de bronze generados, {len(recursos)} recursos')
    return 0


def nueva_fuente(a: argparse.Namespace) -> int:
    definicion = cargar_definicion()
    if any(f['tabla'] == a.tabla for f in definicion['fuentes']):
        sys.exit(f'La fuente {a.tabla} ya existe en dab/fuentes.yml')
    columnas = [c.strip() for c in a.columnas.split(',')]
    clave = [c.strip() for c in a.clave.split(',')]
    entrada = {'tabla': a.tabla, 'origen': a.origen, 'archivo': a.archivo, 'carpeta': a.carpeta,
               'grano': a.grano, 'clave': clave, 'columnas': columnas}
    if a.separador:
        entrada['separador'] = a.separador
    import yaml
    bloque = yaml.safe_dump([entrada], allow_unicode=True, sort_keys=False,
                            default_flow_style=None, width=200)
    fila = [a.tabla, f'bronze.{a.tabla}', a.carpeta, a.archivo, 'csv',
            'punto y coma' if a.separador == ';' else 'coma', a.origen, a.dominio, a.owner,
            a.steward, a.sensibilidad, a.frecuencia, str(a.filas), 'igual']
    # Validar ANTES de escribir nada
    nueva = dict(definicion)
    nueva['fuentes'] = definicion['fuentes'] + [entrada]
    with open(MANIFIESTO, encoding='utf-8') as f:
        cabecera = next(csv.reader(f))
    manifiesto = _leer_manifiesto() + [dict(zip(cabecera, fila))]
    fallos = revisar_definicion(nueva, manifiesto)
    if fallos:
        sys.exit('No se anade la fuente:\n  - ' + '\n  - '.join(fallos))

    with open(DEFINICION, 'a', encoding='utf-8') as f:
        f.write(bloque)
    with open(MANIFIESTO, 'a', encoding='utf-8', newline='') as f:
        csv.writer(f, lineterminator='\n').writerow(fila)
    generar()
    print(f'Fuente {a.tabla} anadida. Siguientes pasos:\n'
          f'  1. Revisar src/pipeline/bronze/*_{a.tabla}.sql\n'
          f'  2. Anadir sus columnas personales al contrato si las tiene\n'
          f'  3. git add, pull request: las puertas de la CI hacen el resto')
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description='Herramienta DAB del bootcamp Olist')
    sub = p.add_subparsers(dest='orden', required=True)
    sub.add_parser('generar', help='Regenera src/pipeline/bronze desde dab/fuentes.yml')
    sub.add_parser('verificar', help='Estructura DAB, definicion y archivos generados')
    n = sub.add_parser('nueva-fuente', help='Anade una fuente: definicion, manifiesto y SQL')
    for arg in ('tabla', 'carpeta', 'archivo', 'columnas', 'clave', 'grano', 'origen',
                'dominio', 'owner', 'steward', 'sensibilidad'):
        n.add_argument(f'--{arg}', required=True)
    n.add_argument('--filas', type=int, required=True)
    n.add_argument('--frecuencia', default='diaria')
    n.add_argument('--separador', default='')
    a = p.parse_args()
    return {'generar': generar, 'verificar': verificar}.get(a.orden, lambda: nueva_fuente(a))()


if __name__ == '__main__':
    sys.exit(main())
