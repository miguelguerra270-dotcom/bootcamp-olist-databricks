"""El ejecutor de SQL no puede cortar una sentencia donde no debe."""
import pytest

from sql_utils import (dividir_sentencias, ejecutar_archivo, es_error_transitorio, es_error_ya_existe,
                       sustituir)


def test_divide_por_punto_y_coma():
    sentencias = dividir_sentencias('SELECT 1;\nSELECT 2;')
    assert [s.sql for s in sentencias] == ['SELECT 1', 'SELECT 2']


def test_respeta_punto_y_coma_en_cadenas_y_comentarios():
    texto = "SELECT 'a;b' AS x; -- comentario; con punto y coma\nSELECT \"c;d\";"
    assert len(dividir_sentencias(texto)) == 2


def test_respeta_bloque_dolar_de_metric_view():
    texto = "CREATE VIEW v WITH METRICS LANGUAGE YAML AS $$\nversion: 1.1\nx: a;b\n$$;\nSELECT 1;"
    sentencias = dividir_sentencias(texto)
    assert len(sentencias) == 2
    assert sentencias[0].sql.endswith('$$')


def test_comilla_duplicada_y_barra_invertida():
    texto = "SELECT 'it''s; ok', 'a\\'b;c';SELECT 2;"
    assert len(dividir_sentencias(texto)) == 2


def test_ignora_bloques_solo_de_comentarios():
    assert dividir_sentencias('-- nada\n/* tampoco */\n;') == []


def test_marca_tolerar_existente_solo_afecta_a_la_siguiente():
    texto = '-- @tolerar_existente\nCREATE GOVERNED TAG x VALUES (\'a\');\nALTER GOVERNED TAG x SET VALUES (\'a\');'
    primera, segunda = dividir_sentencias(texto)
    assert primera.tolerar_existente and not segunda.tolerar_existente


def test_sustituir_falla_si_queda_una_variable():
    assert sustituir('USE CATALOG ${catalogo};', {'catalogo': 'olist_dev'}) == 'USE CATALOG olist_dev;'
    with pytest.raises(ValueError):
        sustituir('${landing}', {'catalogo': 'x'})


class SparkLimitado:
    """Falla con un limite de frecuencia las primeras ``veces`` llamadas."""
    def __init__(self, veces):
        self.veces, self.ejecutado = veces, []

    def sql(self, sentencia):
        if self.veces:
            self.veces -= 1
            raise RuntimeError('RESOURCE_EXHAUSTED: Too many requests. Please wait a moment and try again.')
        self.ejecutado.append(sentencia)


class SparkFalso:
    def __init__(self, falla_con=None):
        self.ejecutado, self.falla_con = [], falla_con

    def sql(self, sentencia):
        if self.falla_con and self.falla_con in sentencia:
            raise RuntimeError('[TAG_ALREADY_EXISTS] The tag already exists')
        self.ejecutado.append(sentencia)


def test_ejecutar_archivo_tolera_solo_lo_marcado(tmp_path):
    archivo = tmp_path / 'x.sql'
    archivo.write_text('-- @tolerar_existente\nCREATE GOVERNED TAG t VALUES (\'a\');\nSELECT 1;', encoding='utf-8')
    spark = SparkFalso(falla_con='CREATE GOVERNED TAG')
    assert ejecutar_archivo(spark, str(archivo), {}, registrar=lambda _: None) == 1

    archivo.write_text('CREATE GOVERNED TAG t VALUES (\'a\');', encoding='utf-8')
    with pytest.raises(RuntimeError):
        ejecutar_archivo(SparkFalso(falla_con='CREATE'), str(archivo), {}, registrar=lambda _: None)

    # Un limite de frecuencia del servicio se reintenta; si persiste, falla
    archivo.write_text("ALTER GOVERNED TAG pii SET VALUES ('email');", encoding='utf-8')
    esperas = []
    assert ejecutar_archivo(SparkLimitado(veces=2), str(archivo), {}, registrar=lambda _: None,
                            esperar=esperas.append) == 1
    assert esperas == [5, 10]
    with pytest.raises(RuntimeError, match='RESOURCE_EXHAUSTED'):
        ejecutar_archivo(SparkLimitado(veces=99), str(archivo), {}, registrar=lambda _: None,
                         esperar=lambda _: None, esperas=(1, 2))


def test_reconoce_errores_de_ya_existe():
    assert es_error_ya_existe(RuntimeError('[POLICY_ALREADY_EXISTS] ...'))
    assert not es_error_ya_existe(RuntimeError('PERMISSION_DENIED'))
    assert es_error_transitorio(RuntimeError('RESOURCE_EXHAUSTED: Too many requests'))
    assert not es_error_transitorio(RuntimeError('PERMISSION_DENIED'))

