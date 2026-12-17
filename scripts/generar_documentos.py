#!/usr/bin/env python3
"""Genera los documentos sinteticos del capitulo de gestion documental.

Todo es FICTICIO: contratos marco con vendedores, politica de devoluciones,
manual de marca, plantilla y acta de comite. Ningun documento corresponde a
un contrato o persona real; los representantes tienen nombres inventados y
los correos usan dominios reservados (RFC 2606).

Convencion de nombres (la que el catalogo documental valida):

    <tipo>__<entidad>-<identificador>__<aaaammdd>__v<nn>.<extension>
    contrato__vendedor-3442f895__20180901__v01.pdf

Casos que se generan a proposito para el ejercicio:
  - un archivo que NO cumple la convencion          -> RECHAZADO
  - una copia exacta de un contrato con otro nombre -> DUPLICADO
  - una version 01 superada por la 02               -> REEMPLAZADO
  - un contrato de 2005 con 10 anos de retencion     -> EXPURGAR

    python scripts/generar_documentos.py
"""
import csv
import random
import shutil
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / 'datos' / 'documentos'
SEMILLA = 20261018
ESTILOS = getSampleStyleSheet()


def pdf(ruta: Path, titulo: str, parrafos: list[str]) -> None:
    doc = SimpleDocTemplate(str(ruta), pagesize=A4, title=titulo, author='Olist (documento sintetico)')
    cuerpo = [Paragraph(titulo, ESTILOS['Title']), Spacer(1, 12)]
    for p in parrafos:
        cuerpo += [Paragraph(p, ESTILOS['BodyText']), Spacer(1, 8)]
    doc.build(cuerpo)


def docx(ruta: Path, titulo: str, parrafos: list[str]) -> None:
    d = Document()
    d.core_properties.title = titulo
    d.core_properties.author = 'Olist (documento sintetico)'
    d.add_heading(titulo, level=1)
    for p in parrafos:
        d.add_paragraph(p)
    d.save(str(ruta))


def contrato(seller_id: str, fecha: str, representante: str, comision: int) -> list[str]:
    return [
        'DOCUMENTO SINTETICO PARA FORMACION. No tiene validez legal.',
        f'Contrato marco de adhesion al marketplace Olist del vendedor {seller_id}, '
        f'firmado el {fecha[:4]}-{fecha[4:6]}-{fecha[6:]}.',
        f'Representante del vendedor: {representante} '
        f'({representante.split()[0].lower()}.{representante.split()[-1].lower()}@example.com).',
        f'Comision de Olist sobre la venta neta: {comision} %. Plazo de liquidacion: 30 dias.',
        'Vigencia: indefinida, con preaviso de 60 dias para la rescision.',
        'Retencion documental: 10 anos desde la firma (politica POL-15).',
    ]


def main() -> None:
    rng = random.Random(SEMILLA)
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    DESTINO.mkdir(parents=True)

    with open(RAIZ / 'datos' / 'olist' / 'olist_sellers_dataset.csv', encoding='utf-8') as f:
        vendedores = [r['seller_id'] for r in csv.DictReader(f)][:6]
    nombres = ['Marcos Pereira', 'Juliana Rocha', 'Felipe Andrade', 'Carla Mendes', 'Rafael Nunes', 'Bianca Lopes']

    generados = []
    for sid, rep in zip(vendedores[:5], nombres):
        ruta = DESTINO / f'contrato__vendedor-{sid[:8]}__20180901__v01.pdf'
        pdf(ruta, f'Contrato marco de vendedor {sid[:8]}', contrato(sid, '20180901', rep, rng.choice([12, 15, 18])))
        generados.append(ruta)

    # Contrato antiguo: 2005 + 10 anos de retencion -> EXPURGAR
    antiguo = DESTINO / f'contrato__vendedor-{vendedores[5][:8]}__20050315__v01.pdf'
    pdf(antiguo, f'Contrato marco de vendedor {vendedores[5][:8]}', contrato(vendedores[5], '20050315', nombres[5], 20))

    # Copia exacta con otro nombre -> DUPLICADO (misma huella sha256)
    shutil.copyfile(generados[0], DESTINO / f'contrato__vendedor-{vendedores[0][:8]}__20180902__v01.pdf')

    # Nombre fuera de la convencion -> RECHAZADO
    shutil.copyfile(generados[1], DESTINO / 'Contrato FINAL (2).pdf')

    # Politica de devoluciones: v01 reemplazada por v02
    (DESTINO / 'politica__olist-devoluciones__20170101__v01.md').write_text(
        '# Politica de devoluciones de Olist (v01)\n\nDOCUMENTO SINTETICO PARA FORMACION.\n\n'
        'El cliente puede devolver un producto en los 7 dias siguientes a la entrega.\n', encoding='utf-8')
    (DESTINO / 'politica__olist-devoluciones__20180101__v02.md').write_text(
        '# Politica de devoluciones de Olist (v02)\n\nDOCUMENTO SINTETICO PARA FORMACION.\n\n'
        'El cliente puede devolver un producto en los 30 dias siguientes a la entrega.\n'
        'El reembolso se emite al mismo medio de pago en un plazo de 10 dias.\n'
        'Contacto: devoluciones@example.org\n', encoding='utf-8')

    docx(DESTINO / 'manual__olist-marca__20170601__v01.docx', 'Manual de marca de Olist',
         ['DOCUMENTO SINTETICO PARA FORMACION.',
          'Uso del logotipo, paleta de colores y tono de comunicacion con vendedores y clientes.',
          'Todo material comercial pasa por revision de gerencia_comercial.'])
    docx(DESTINO / 'plantilla__olist-contrato-vendedor__20180101__v03.docx', 'Plantilla de contrato marco de vendedor',
         ['DOCUMENTO SINTETICO PARA FORMACION.',
          'Campos a completar: identificador del vendedor, representante, comision, fecha de firma.',
          'Las versiones firmadas se archivan en PDF con la convencion contrato__vendedor-<id>__<aaaammdd>__v<nn>.pdf'])
    pdf(DESTINO / 'acta__gobierno-comite__20181015__v01.pdf', 'Acta del comite de gobierno de datos',
        ['DOCUMENTO SINTETICO PARA FORMACION.',
         'Asistentes: especialista de gobierno, owners de negocio de comercial, clientes y operaciones.',
         'Acuerdos: (1) aprobar la clasificacion del CRM; (2) aprobar las reglas de supervivencia R1-R4 '
         'del registro maestro de cliente; (3) adoptar la convencion de nombres documental.'])

    archivos = sorted(p.name for p in DESTINO.iterdir())
    print(f'{len(archivos)} documentos en {DESTINO}:')
    for a in archivos:
        print('  ', a)


if __name__ == '__main__':
    main()
