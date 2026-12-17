"""Utilidades para ejecutar los archivos SQL de gobierno y consumo.

Funciones puras salvo ``ejecutar_archivo``, que recibe la sesion de Spark
como argumento: asi todo se prueba con pytest sin Databricks.

Convenciones de los archivos .sql de src/gobierno y src/consumo:
  - ``${catalogo}`` se sustituye por el catalogo del entorno.
  - Las sentencias terminan en ``;``.
  - Un comentario ``-- @tolerar_existente`` justo antes de una sentencia
    hace que un error de "ya existe" no detenga la ejecucion.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass

MARCA_TOLERAR = '@tolerar_existente'
_ERRORES_YA_EXISTE = ('ALREADY_EXISTS', 'ALREADY EXISTS', 'already exists')
# Limites de frecuencia del servicio: no son errores del SQL, se reintentan.
# Las etiquetas gobernadas son ~20 llamadas seguidas a la misma API y en
# Free Edition superan el limite (RESOURCE_EXHAUSTED: Too many requests).
_ERRORES_TRANSITORIOS = ('RESOURCE_EXHAUSTED', 'Too many requests', 'TEMPORARILY_UNAVAILABLE')
ESPERAS_REINTENTO = (5, 10, 20, 40, 60)   # segundos; ~2 min en el peor caso


@dataclass(frozen=True)
class Sentencia:
    sql: str
    tolerar_existente: bool = False


def sustituir(texto: str, variables: dict[str, str]) -> str:
    """Sustituye ``${clave}`` por su valor. Falla si queda alguna sin resolver."""
    for clave, valor in variables.items():
        texto = texto.replace('${' + clave + '}', valor)
    pendientes = re.findall(r'\$\{(\w+)\}', texto)
    if pendientes:
        raise ValueError(f'Variables sin valor en el SQL: {sorted(set(pendientes))}')
    return texto


def dividir_sentencias(texto: str) -> list[Sentencia]:
    """Divide un script en sentencias respetando comillas, comentarios y bloques $$.

    Un ``;`` dentro de una cadena, de un comentario o de un bloque ``$$ ... $$``
    (el YAML de una metric view) no corta la sentencia.
    """
    sentencias: list[Sentencia] = []
    actual: list[str] = []
    tiene_codigo = False
    tolerar = False
    i, n = 0, len(texto)

    def cerrar() -> None:
        nonlocal actual, tiene_codigo, tolerar
        sql = ''.join(actual).strip()
        if tiene_codigo and sql:
            sentencias.append(Sentencia(sql=sql, tolerar_existente=tolerar))
        actual, tiene_codigo, tolerar = [], False, False

    while i < n:
        c = texto[i]
        dos = texto[i:i + 2]

        if dos == '--':                                   # comentario de linea
            fin = texto.find('\n', i)
            fin = n if fin == -1 else fin
            comentario = texto[i:fin]
            if MARCA_TOLERAR in comentario and not tiene_codigo:
                tolerar = True
            actual.append(comentario)
            i = fin
            continue

        if dos == '/*':                                   # comentario de bloque
            fin = texto.find('*/', i + 2)
            fin = n if fin == -1 else fin + 2
            actual.append(texto[i:fin])
            i = fin
            continue

        if dos == '$$':                                   # bloque literal
            fin = texto.find('$$', i + 2)
            fin = n if fin == -1 else fin + 2
            actual.append(texto[i:fin])
            tiene_codigo = True
            i = fin
            continue

        if c in ("'", '"', '`'):                          # cadenas e identificadores
            j = i + 1
            while j < n:
                if texto[j] == '\\' and c != '`':
                    j += 2
                    continue
                if texto[j] == c:
                    if j + 1 < n and texto[j + 1] == c:   # comilla duplicada
                        j += 2
                        continue
                    break
                j += 1
            actual.append(texto[i:j + 1])
            tiene_codigo = True
            i = j + 1
            continue

        if c == ';':
            cerrar()
            i += 1
            continue

        if not c.isspace():
            tiene_codigo = True
        actual.append(c)
        i += 1

    cerrar()
    return sentencias


def es_error_ya_existe(error: Exception) -> bool:
    mensaje = str(error)
    return any(marca in mensaje for marca in _ERRORES_YA_EXISTE)


def es_error_transitorio(error: Exception) -> bool:
    mensaje = str(error)
    return any(marca in mensaje for marca in _ERRORES_TRANSITORIOS)


def ejecutar_archivo(spark, ruta: str, variables: dict[str, str], registrar=print,
                     esperar=time.sleep, esperas=ESPERAS_REINTENTO) -> int:
    """Ejecuta un archivo SQL sentencia a sentencia. Devuelve cuantas ejecuto.

    Un limite de frecuencia del servicio se reintenta con esperas crecientes;
    cualquier otro error detiene la ejecucion (salvo "ya existe" en las
    sentencias marcadas con @tolerar_existente).
    """
    with open(ruta, encoding='utf-8') as f:
        texto = sustituir(f.read(), variables)

    ejecutadas = 0
    for numero, sentencia in enumerate(dividir_sentencias(texto), start=1):
        primera_linea = next(
            (l.strip() for l in sentencia.sql.splitlines()
             if l.strip() and not l.strip().startswith('--')), '')
        for intento in range(len(esperas) + 1):
            try:
                spark.sql(sentencia.sql)
                ejecutadas += 1
                registrar(f'  [{numero:02d}] OK      {primera_linea[:90]}')
                break
            except Exception as error:  # noqa: BLE001 - se reclasifica abajo
                if sentencia.tolerar_existente and es_error_ya_existe(error):
                    registrar(f'  [{numero:02d}] EXISTE  {primera_linea[:90]}')
                    break
                if es_error_transitorio(error) and intento < len(esperas):
                    registrar(f'  [{numero:02d}] ESPERA  {esperas[intento]} s (limite de frecuencia del servicio)')
                    esperar(esperas[intento])
                    continue
                registrar(f'  [{numero:02d}] ERROR   {primera_linea[:90]}')
                raise
    return ejecutadas
