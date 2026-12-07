#!/usr/bin/env python3
"""Confere capsula_assinatura.py contra vetores_assinatura.json (os mesmos vetores da moeda).

Refaz, com o código deste repositório, as chaves públicas, os endereços e as 13
assinaturas dos três níveis, e compara byte a byte. Uma implementação em outra
linguagem acerta quando chega nos mesmos números.

Uso:  python3 conferir_assinatura.py
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

import capsula_assinatura as S

V = json.loads(Path(__file__).with_name("vetores_assinatura.json").read_text(encoding="utf-8"))
erros = []


def igual(nome, a, b):
    if a != b:
        erros.append(f"{nome}: esperado {b!r}, veio {a!r}")


for nv in V["niveis"]:
    x = S.NIVEIS_POR_NOME[nv["nome"]]
    igual(nv["nome"] + " parâmetros", [x.n, x.h, x.d, x.a, x.k, x.cabecalho.hex(), x.tamanho],
          [nv["n"], nv["h"], nv["d"], nv["a"], nv["k"], nv["cabecalho"], nv["tamanho_da_assinatura"]])
igual("nível da rede", S.PADRAO.nome, V["nivel_da_rede"])
for m in V["mistura"]:
    igual("shake256", hashlib.shake_256(bytes.fromhex(m["entrada"])).hexdigest(m["saida"]), m["shake256"])

# embrulho do pedido HTTP da moeda: 4 bytes de tamanho + assinatura, 4 bytes + assinatura da tx, corpo
e = V["embrulho"]
a, t = bytes.fromhex(e["assinatura"]), bytes.fromhex(e["assinatura_tx"])
igual("embrulho", (struct.pack(">I", len(a)) + a + struct.pack(">I", len(t)) + t + bytes.fromhex(e["corpo"])).hex(), e["viaja"])

n_ass = 0
for ch in V["chaves"]:
    nivel = S.NIVEIS_POR_NOME[ch["nivel"]]
    c = S.Chave(bytes.fromhex(ch["semente"]), nivel)
    rotulo = f'{ch["nivel"]}/{ch["semente"][:8]}'
    igual(rotulo + " ident", c.ident.hex(), ch["ident"])
    igual(rotulo + " topo", c.topo.hex(), ch["topo"])
    igual(rotulo + " pública", c.publica.hex(), ch["publica"])
    igual(rotulo + " endereço", S.endereco_de_chave(c.publica)[0], ch["endereco"])
    for item in ch["assinaturas"]:
        msg = bytes.fromhex(item["mensagem"])
        ass = c.assinar(msg)
        n_ass += 1
        igual(rotulo + " sha256 da assinatura", hashlib.sha256(ass).hexdigest(), item["sha256_da_assinatura"])
        if "assinatura" in item:
            igual(rotulo + " assinatura inteira", ass.hex(), item["assinatura"])
        if not S.conferir(c.publica, msg, ass):
            erros.append(rotulo + ": a própria assinatura não confere")

if erros:
    print("\n".join(erros))
    sys.exit(1)
print(f"OK: 3 níveis, {len(V['chaves'])} chaves e {n_ass} assinaturas iguais aos vetores, byte a byte.")
