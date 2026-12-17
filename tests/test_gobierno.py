"""Puerta 4 y repositorio real: el gobierno del propio proyecto cumple."""
from pathlib import Path

import verificar_gobierno as vg
from registrar_despliegue import filas_desde_resumen

RAIZ = Path(__file__).resolve().parents[1]


def test_el_repositorio_cumple_su_propio_gobierno():
    assert vg.main() == 0


def test_grano_obligatorio_en_el_comment():
    sin_grano = "CREATE OR REFRESH MATERIALIZED VIEW gold.x COMMENT 'Tabla de ventas' AS SELECT 1;"
    con_grano = "CREATE OR REFRESH MATERIALIZED VIEW gold.y COMMENT 'Grano: una fila por venta' AS SELECT 1;"
    assert vg.revisar_granos({'a.sql': sin_grano}) == ['gold.x: el COMMENT no declara el grano (a.sql)']
    assert vg.revisar_granos({'b.sql': con_grano}) == []


def test_etiquetas_sql_y_contrato_deben_coincidir():
    sql = "ALTER GOVERNED TAG pii SET VALUES ('email', 'nombre');"
    assert vg.revisar_etiquetas_sql(sql, {'etiquetas': {'pii': ['email', 'nombre']}}) == []
    assert vg.revisar_etiquetas_sql(sql, {'etiquetas': {'pii': ['email']}})


def test_minimizacion_ignora_comentarios():
    assert vg.revisar_minimizacion({'g.sql': '-- direccion se queda en silver\nSELECT 1'}) == []
    assert vg.revisar_minimizacion({'g.sql': 'SELECT direccion FROM t'})


def test_politica_con_archivo_inexistente():
    politicas = [{'politica_id': 'POL-99', 'archivo': 'no/existe.sql'}]
    assert vg.revisar_politicas(politicas, lambda _: False) == ['POL-99: el archivo no/existe.sql no existe']


def test_csv_de_gobierno_bien_formados():
    import csv
    for archivo in (RAIZ / 'gobierno').glob('*.csv'):
        with open(archivo, encoding='utf-8') as f:
            filas = list(csv.reader(f))
        anchos = {len(fila) for fila in filas}
        assert len(anchos) == 1, f'{archivo.name}: filas con distinto numero de columnas {anchos}'


def test_resumen_del_bundle_a_filas():
    resumen = {'resources': {'jobs': {'olist_gobierno': {'id': '42', 'name': 'olist_gobierno', 'url': 'u'}}}}
    assert filas_desde_resumen(resumen) == [('jobs', 'olist_gobierno', '42', 'olist_gobierno', 'u')]


def test_areas_dama():
    areas = [{'codigo': 'seguridad'}, {'codigo': 'calidad'}]
    assert vg.revisar_dama([{'politica_id': 'P1', 'area_dama': 'seguridad'},
                            {'politica_id': 'P2', 'area_dama': 'calidad'}], areas) == []
    fallos = vg.revisar_dama([{'politica_id': 'P1', 'area_dama': 'inventada'}], areas)
    assert "P1: area_dama 'inventada' no esta en gobierno/dama_areas.csv" in fallos
    assert 'area DAMA calidad: ninguna politica la implementa' in fallos


def test_convencion_documental_del_sql_y_de_los_documentos():
    """La regex del catalogo documental acepta los nombres correctos y rechaza el mal nombrado."""
    import csv
    import re
    sql = (RAIZ / 'src' / 'documental' / '02_registrar_documentos.sql').read_text(encoding='utf-8')
    patron = re.search(r"nombre_archivo RLIKE '([^']+)'", sql).group(1).replace('\\\\', '\\')
    nombres = sorted(p.name for p in (RAIZ / 'datos' / 'documentos').iterdir())
    rechazados = [n for n in nombres if not re.match(patron, n)]
    assert rechazados == ['Contrato FINAL (2).pdf']
    with open(RAIZ / 'gobierno' / 'tipos_documentales.csv', encoding='utf-8') as f:
        tipos = {r['tipo']: r for r in csv.DictReader(f)}
    for n in nombres:
        if n not in rechazados:
            tipo, ext = n.split('__')[0], n.rsplit('.', 1)[1]
            assert ext in tipos[tipo]['formatos_admitidos'].split('|'), n
