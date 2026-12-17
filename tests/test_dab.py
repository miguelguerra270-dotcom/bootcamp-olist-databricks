"""DAB: plantilla, definicion de fuentes y estructura del repositorio."""
import dab

PLANTILLA = dab.PLANTILLA.read_text(encoding='utf-8')
FUENTE = {'tabla': 'devoluciones', 'origen': 'Olist / ERP', 'archivo': 'devoluciones.csv',
          'carpeta': 'olist/devoluciones', 'grano': 'una fila por devolucion',
          'clave': ['order_id', 'linea'], 'columnas': ['order_id', 'linea', 'motivo']}
FILA = {'tabla_bronze': 'bronze.devoluciones', 'ruta_landing': 'olist/devoluciones',
        'archivo': 'devoluciones.csv'}


def test_renderizar_produce_la_streaming_table():
    sql = dab.renderizar(FUENTE, PLANTILLA)
    assert 'CREATE OR REFRESH STREAMING TABLE bronze.devoluciones' in sql
    assert 'EXPECT (order_id IS NOT NULL AND linea IS NOT NULL)' in sql
    assert "schema => 'order_id STRING, linea STRING, motivo STRING'" in sql
    assert "'${landing}/olist/devoluciones/'" in sql
    assert 'multiLine' not in sql and 'pipelines.reset.allowed' not in sql


def test_opciones_de_lectura_y_proteccion():
    sql = dab.renderizar({**FUENTE, 'multilinea': True, 'separador': ';', 'proteger_historia': True}, PLANTILLA)
    assert 'multiLine => TRUE' in sql and "sep => ';'" in sql
    assert "'pipelines.reset.allowed' = 'false'" in sql


def test_definicion_valida_y_errores():
    assert dab.revisar_definicion({'fuentes': [FUENTE]}, [FILA]) == []
    mala = {**FUENTE, 'clave': ['no_existe']}
    assert 'devoluciones: la clave no_existe no esta entre las columnas' in dab.revisar_definicion({'fuentes': [mala]}, [FILA])
    assert any('sin fila en gobierno/source_manifest.csv' in f for f in dab.revisar_definicion({'fuentes': [FUENTE]}, []))
    assert any('no en dab/fuentes.yml' in f for f in dab.revisar_definicion({'fuentes': []}, [FILA]))


def test_detecta_edicion_manual_y_archivos_sueltos():
    esperados = {'01_devoluciones.sql': 'A'}
    assert dab.revisar_generados(esperados, {'01_devoluciones.sql': 'A'}) == []
    fallos = dab.revisar_generados(esperados, {'01_devoluciones.sql': 'B', '99_manual.sql': 'X'})
    assert len(fallos) == 2


def test_estructura():
    assert dab.revisar_estructura(['src/pipeline/gold/01_x.sql', 'resources/a.job.yml'], {}) == []
    fallos = dab.revisar_estructura(['notebooks/x.ipynb', 'src/pipeline/x.sql', 'src/varios/a.py',
                                     'resources/trabajo.yml'], {})
    assert len(fallos) == 5
    assert dab.revisar_estructura([], {'resources/a.job.yml': 'notebook_path: ../src/no/existe.py'})


def test_el_repositorio_cumple_dab():
    assert dab.verificar() == 0
