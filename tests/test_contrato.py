"""Reglas del contrato de gobierno y su traduccion a SQL."""
from contrato import (revisar_contrato, sentencia_certificacion, sentencias_bronze,
                      sentencias_contrato, tipo_alter)

ETIQUETAS = {
    'sensibilidad': ['publico', 'interno', 'confidencial', 'restringido'],
    'pii': ['nombre', 'email', 'direccion'],
    'dominio': ['clientes'], 'cde': ['si'], 'rls': ['estado'],
    'owner_negocio': ['gerencia_clientes'], 'steward': ['gobierno_clientes'],
}
TABLA_OK = {'dominio': 'clientes', 'sensibilidad': 'restringido',
            'owner_negocio': 'gerencia_clientes', 'steward': 'gobierno_clientes',
            'columnas': {'email': {'descripcion': 'Email', 'pii': 'email'}}}


def contrato(**tablas):
    return {'etiquetas': ETIQUETAS, 'tablas': tablas}


def test_contrato_correcto_no_tiene_fallos():
    assert revisar_contrato(contrato(**{'gold.dim_customer': TABLA_OK}),
                            {'gold.dim_customer': 'x.sql'}, [], {'direccion'}) == []


def test_tabla_del_pipeline_sin_contrato():
    fallos = revisar_contrato(contrato(), {'gold.fct_sales': 'x.sql', 'bronze.orders': 'y.sql'}, [], set())
    assert fallos == ['gold.fct_sales: definida en el pipeline pero ausente del contrato']


def test_falta_etiqueta_obligatoria_y_valor_no_permitido():
    tabla = {**TABLA_OK, 'steward': None, 'dominio': 'marketing'}
    fallos = revisar_contrato(contrato(**{'gold.t': tabla}), {}, [], set())
    assert 'gold.t: falta la etiqueta de tabla steward' in fallos
    assert 'gold.t: dominio=marketing no es un valor permitido' in fallos


def test_pii_en_tabla_interna():
    tabla = {**TABLA_OK, 'sensibilidad': 'interno'}
    assert any('pii=email en una tabla interno' in f for f in
               revisar_contrato(contrato(**{'silver.t': tabla}), {}, [], set()))


def test_minimizacion_en_gold():
    tabla = {**TABLA_OK, 'columnas': {'dir': {'descripcion': 'd', 'pii': 'direccion'}}}
    fallos = revisar_contrato(contrato(**{'gold.t': tabla}), {}, [], {'direccion'})
    assert 'gold.t.dir: pii=direccion prohibida en gold (POL-03)' in fallos
    # en silver la misma columna es legitima
    assert revisar_contrato(contrato(**{'silver.t': tabla}), {}, [], {'direccion'}) == []


def test_cde_sin_marcar():
    cde = [{'cde_id': 'CDE-01', 'tabla': 'gold.dim_customer', 'columna': 'email'}]
    assert revisar_contrato(contrato(**{'gold.dim_customer': TABLA_OK}), {}, cde, set()) == [
        'CDE-01: gold.dim_customer.email no tiene cde: si en el contrato']


def test_sentencias_usan_el_alter_correcto_y_escapan_comillas():
    cfg = {**TABLA_OK, 'columnas': {'email': {'descripcion': "Email del cliente's", 'pii': 'email'}}}
    sentencias, ausentes = sentencias_contrato(
        {'tablas': {'gold.dim_customer': cfg, 'gold.no_existe': TABLA_OK}},
        {'gold.dim_customer': 'MATERIALIZED_VIEW'})
    assert ausentes == ['gold.no_existe']
    assert sentencias[0].startswith('ALTER MATERIALIZED VIEW gold.dim_customer SET TAGS (')
    assert "COMMENT 'Email del cliente\\'s'" in sentencias[1]
    assert sentencias[2].endswith("SET TAGS ('pii' = 'email')")


def test_tipo_alter():
    assert tipo_alter('STREAMING_TABLE') == 'STREAMING TABLE'
    assert tipo_alter('MANAGED') == 'TABLE'


def test_bronze_desde_manifiesto():
    fila = {'tabla_bronze': 'bronze.orders', 'dominio': 'comercial', 'sensibilidad': 'interno',
            'owner_negocio': 'gerencia_comercial', 'steward': 'gobierno_comercial'}
    [sql] = sentencias_bronze([fila], {'bronze.orders': 'STREAMING_TABLE'})
    assert sql.startswith('ALTER STREAMING TABLE bronze.orders SET TAGS (')


def test_certificacion():
    assert "'system.certification_status' = 'certified'" in sentencia_certificacion('gold.t', 'MATERIALIZED_VIEW', True)
    assert 'UNSET TAGS' in sentencia_certificacion('gold.t', 'MATERIALIZED_VIEW', False)
