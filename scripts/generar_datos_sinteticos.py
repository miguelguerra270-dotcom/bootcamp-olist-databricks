#!/usr/bin/env python3
"""Genera las dos fuentes sinteticas del laboratorio. Determinista (semilla fija).

1. datos/crm/clientes_crm.csv
   Simula la exportacion del CRM que el area comercial de Olist deja en una
   carpeta compartida (la capa Landing de archivos planos). Una fila
   por persona (customer_unique_id de Olist) con datos personales FICTICIOS:
   nombre, email, telefono, direccion y fecha de nacimiento. Existe para que
   el gobierno de datos tenga PII real que clasificar, etiquetar y enmascarar.
   Separador ';' a proposito: asi llegan los Excel exportados en es/pt-BR.

2. datos/simulacion/sellers_cambios_lote_01.csv y _lote_02.csv
   Simulan los cambios de vendedores a lo largo del tiempo. El lote 01 es la foto
   completa de los vendedores; el lote 02 trae 60 vendedores que cambiaron de
   ciudad. Subir el lote 02 despues del primer refresco produce historia SCD
   tipo 2 en silver.sellers_historia.

Ningun dato personal corresponde a una persona real. Los correos usan los
dominios reservados example.com / example.org / example.net (RFC 2606).

    python scripts/generar_datos_sinteticos.py
"""
import csv
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
OLIST = RAIZ / 'datos' / 'olist'
SEMILLA = 20261004

NOMBRES = ['Ana', 'Beatriz', 'Bruno', 'Camila', 'Carlos', 'Daniela', 'Diego', 'Eduardo',
           'Fernanda', 'Gabriel', 'Helena', 'Igor', 'Isabela', 'Joao', 'Julia', 'Larissa',
           'Leonardo', 'Luana', 'Lucas', 'Mariana', 'Mateus', 'Natalia', 'Paulo', 'Rafael',
           'Renata', 'Rodrigo', 'Sofia', 'Thiago', 'Valentina', 'Vinicius']
APELLIDOS = ['Almeida', 'Barbosa', 'Cardoso', 'Carvalho', 'Costa', 'Dias', 'Ferreira',
             'Gomes', 'Lima', 'Martins', 'Melo', 'Moreira', 'Nascimento', 'Oliveira',
             'Pereira', 'Ribeiro', 'Rocha', 'Santos', 'Silva', 'Souza', 'Teixeira', 'Vieira']
CALLES = ['Rua das Flores', 'Avenida Paulista', 'Rua XV de Novembro', 'Rua da Praia',
          'Avenida Brasil', 'Rua Sete de Setembro', 'Rua do Comercio', 'Avenida Atlantica',
          'Rua Sao Joao', 'Rua Bela Vista']
DOMINIOS = ['example.com', 'example.org', 'example.net']
DDD = {'SP': '11', 'RJ': '21', 'MG': '31', 'RS': '51', 'PR': '41', 'SC': '48', 'BA': '71'}


def sin_acentos(texto: str) -> str:
    return texto.lower().replace(' ', '.')


def generar_crm(rng: random.Random) -> int:
    personas = {}
    with open(OLIST / 'olist_customers_dataset.csv', encoding='utf-8') as f:
        for fila in csv.DictReader(f):
            personas.setdefault(fila['customer_unique_id'], fila)

    destino = RAIZ / 'datos' / 'crm' / 'clientes_crm.csv'
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['customer_unique_id', 'nombre_completo', 'email', 'telefono',
                    'direccion', 'fecha_nacimiento', 'segmento',
                    'consentimiento_marketing', 'fecha_alta_crm'])
        for uid in sorted(personas):
            fila = personas[uid]
            nombre = rng.choice(NOMBRES)
            apellido = f'{rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}'
            email = f'{sin_acentos(nombre)}.{sin_acentos(apellido)}{rng.randint(1, 999)}@{rng.choice(DOMINIOS)}'
            ddd = DDD.get(fila['customer_state'], str(rng.randint(61, 99)))
            telefono = f'+55 {ddd} 9{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}'
            direccion = (f'{rng.choice(CALLES)}, {rng.randint(1, 3500)} - '
                         f'{fila["customer_city"].title()}/{fila["customer_state"]} - '
                         f'CEP {fila["customer_zip_code_prefix"]}-{rng.randint(0, 999):03d}')
            nacimiento = f'{rng.randint(1950, 2004)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}'
            segmento = rng.choices(['estandar', 'premium', 'corporativo'], [80, 15, 5])[0]
            consentimiento = rng.choices(['true', 'false'], [62, 38])[0]
            alta = f'{rng.randint(2015, 2018)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}'
            w.writerow([uid, f'{nombre} {apellido}', email, telefono, direccion,
                        nacimiento, segmento, consentimiento, alta])
    return len(personas)


def generar_lotes_sellers(rng: random.Random) -> tuple[int, int]:
    with open(OLIST / 'olist_sellers_dataset.csv', encoding='utf-8') as f:
        sellers = list(csv.DictReader(f))

    carpeta = RAIZ / 'datos' / 'simulacion'
    carpeta.mkdir(parents=True, exist_ok=True)
    columnas = ['seller_id', 'seller_zip_code_prefix', 'seller_city', 'seller_state', 'actualizado_en']

    with open(carpeta / 'sellers_cambios_lote_01.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(columnas)
        for s in sellers:
            w.writerow([s['seller_id'], s['seller_zip_code_prefix'], s['seller_city'],
                        s['seller_state'], '2018-09-01 00:00:00'])

    destinos = [('rio de janeiro', 'RJ', '20040'), ('belo horizonte', 'MG', '30110'),
                ('curitiba', 'PR', '80010'), ('porto alegre', 'RS', '90010')]
    movidos = rng.sample(sellers, 60)
    with open(carpeta / 'sellers_cambios_lote_02.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(columnas)
        for s in movidos:
            ciudad, estado, cp = rng.choice([d for d in destinos if d[1] != s['seller_state']])
            w.writerow([s['seller_id'], cp, ciudad, estado, '2018-10-01 00:00:00'])
    return len(sellers), len(movidos)


if __name__ == '__main__':
    rng = random.Random(SEMILLA)
    n_crm = generar_crm(rng)
    n_lote1, n_lote2 = generar_lotes_sellers(rng)
    print(f'clientes_crm.csv: {n_crm} personas')
    print(f'sellers_cambios_lote_01.csv: {n_lote1} filas | lote_02: {n_lote2} filas')
