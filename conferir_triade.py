#!/usr/bin/env python3
"""Confere triade_capsula.py contra vetores_triade_rede.json (os mesmos vetores da rede de teste).

Parte da seed do BIP-39 de cada caso e refaz as três pontas, o ident, as chaves públicas e as
marcas dos três lados, o centro, o endereço e a assinatura da carteira, byte a byte. Uma
implementação em outra linguagem acerta quando chega nos mesmos números.

Uso:  python3 conferir_triade.py
"""
import hashlib
import json
import sys
from pathlib import Path

import capsula_assinatura as A
import triade_capsula as T

V = json.loads(Path(__file__).with_name("vetores_triade_rede.json").read_text(encoding="utf-8"))["casos"]
erros = []


def igual(nome, veio, esperado):
    if veio != esperado:
        erros.append(f"{nome}: esperado {str(esperado)[:60]!r}, veio {str(veio)[:60]!r}")


for n, c in enumerate(V, 1):
    seed = bytes.fromhex(c["seed"])
    pontas = T.pontas_da_seed(seed)
    ident = T.ident_das_pontas(pontas)
    f = T.criar_da_seed(seed)
    k = [T._segredo_da_ponta(ident, v, pontas[v], bytes(32)) for v in range(3)]
    pubs = [A.chave_de(T._semente_do_ramo(T.LADOS, ident, r, k)).publica for r in range(3)]
    msg = bytes.fromhex(c["mensagem_hex"])
    s = T.assinar_da_seed(seed, msg)
    igual(f"caso {n}: base", hashlib.sha256(b"capsula_triade_v1:" + seed).hexdigest(), c["base"])
    igual(f"caso {n}: pontas", [p.hex() for p in pontas], c["pontas"])
    igual(f"caso {n}: ident", ident.hex(), c["ident"])
    igual(f"caso {n}: k", [x.hex() for x in k], c["k"])
    igual(f"caso {n}: chaves dos lados", [p.hex() for p in pubs], c["pub_dos_lados"])
    igual(f"caso {n}: marcas", [x.hex() for x in f.compromissos], c["marcas"])
    igual(f"caso {n}: centro", f.centro.hex(), c["centro"])
    igual(f"caso {n}: endereço", f.endereco, c["endereco"])
    igual(f"caso {n}: ficha", f.texto(), c["ficha"])
    igual(f"caso {n}: tamanho da assinatura", len(s), c["assinatura_tamanho"])
    igual(f"caso {n}: cabeçalho da assinatura", s[:4].hex(), c["assinatura_cabecalho"])
    igual(f"caso {n}: sha256 da assinatura", hashlib.sha256(s).hexdigest(), c["assinatura_sha256"])
    igual(f"caso {n}: a assinatura fecha no centro", T.conferir(f.centro, msg, s), True)
    igual(f"caso {n}: não fecha com outra mensagem", T.conferir(f.centro, msg + b"!", s), False)
    antiga = A.chave_de(hashlib.sha256(b"capsula_auth_v1:" + seed).digest()).publica
    igual(f"caso {n}: chave antiga", antiga.hex(), c["chave_antiga"])
    igual(f"caso {n}: endereço antigo", T.endereco_do_centro(antiga), c["endereco_antigo"])

if erros:
    print("NÃO CONFERE:")
    for e in erros:
        print("  -", e)
    sys.exit(1)
print(f"Confere: {len(V)} carteiras. Das 24 palavras às pontas, ao centro, ao endereço e à assinatura, tudo igual aos vetores.")
