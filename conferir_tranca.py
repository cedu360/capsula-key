#!/usr/bin/env python3
"""Confere capsula_tranca.py contra vetores_tranca.json (os mesmos vetores da rede de teste).

Refaz a mistura, a tabela que nasce do Mapa dos 9 Reinos, o ruído, as chaves, os pacotes,
as épocas e as sementes das carteiras, e compara com os vetores. Uma implementação em outra
linguagem acerta quando chega nos mesmos números.

Uso:  python3 conferir_tranca.py
"""
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import capsula_tranca as T

V = json.loads(Path(__file__).with_name("vetores_tranca.json").read_text(encoding="utf-8"))
erros = []
sha = lambda b: hashlib.sha256(b).hexdigest()


def igual(nome, veio, esperado):
    if veio != esperado:
        erros.append(f"{nome}: esperado {str(esperado)[:60]!r}, veio {str(veio)[:60]!r}")


p = V["parametros"]
igual("parâmetros", [T.N, T.NB, T.Q, T.LEN, list(T.T_RUIDO), T.TAM_PUBLICA, T.TAM_PACOTE, T.TAM_SEGREDO, T.SEGUNDOS_DA_EPOCA],
      [p["N"], p["NB"], p["Q"], p["LEN"], p["tabela_do_ruido"], p["bytes_da_publica"], p["bytes_do_pacote"],
       p["bytes_do_segredo"], p["segundos_da_epoca"]])

for m in V["mistura"]:
    igual("mistura", T.H(*[bytes.fromhex(x) for x in m["partes"]], n=m["saida"]).hex(), m["shake256"])

# a tabela pública, nascida do Mapa
igual("Mapa", T.MAPA.hex(), V["tabela"]["mapa"])
linhas, _ = T.tabela()
igual("tabela: primeiros 8", T._casas(linhas[0], T.N)[:8], V["tabela"]["primeiros_8"])
igual("tabela inteira", sha(b"".join(T._bytes16(T._casas(l, T.N)) for l in linhas)), V["tabela"]["sha256"])

for r in V["ruido"]:
    igual("ruído", T.ruido(r["etiqueta"].encode(), bytes.fromhex(r["semente"]), 24), r["primeiros_24"])

for i, c in enumerate(V["chaves"]):
    ch = T.da_semente(bytes.fromhex(c["semente"]))
    igual(f"chave {i}: pública", sha(ch.publica), c["sha256_da_publica"])
    igual(f"chave {i}: digital", T.digital(ch.publica).hex(), c["digital"])
    igual(f"chave {i}: recusa", ch.recusa.hex(), c["recusa"])
    segredo, pacote = T.tranca(ch.publica, bytes.fromhex(c["mu"]))
    igual(f"chave {i}: pacote", sha(pacote), c["sha256_do_pacote"])
    igual(f"chave {i}: segredo de quem tranca", segredo.hex(), c["segredo"])
    igual(f"chave {i}: segredo de quem abre", T.abre(ch, pacote).hex(), c["segredo"])
    mexido = bytearray(pacote)
    mexido[77] ^= 4
    igual(f"chave {i}: pacote mexido", T.abre(ch, bytes(mexido)).hex(), c["segredo_do_pacote_mexido_no_byte_77"])
    if "publica" in c:
        igual(f"chave {i}: pública inteira", ch.publica.hex(), c["publica"])
        igual(f"chave {i}: pacote inteiro", pacote.hex(), c["pacote"])

for e in V["epocas"]:
    if "horario_unix" in e:
        igual("época do horário", T.epoca_de(e["horario_unix"]), e["epoca"])
    else:
        igual("semente da época", T.semente_da_epoca(bytes.fromhex(e["semente"]), e["epoca"]).hex(), e["semente_da_epoca"])

# das palavras à chave de trancar da semana (BIP-39: PBKDF2 das palavras, em NFKD)
for c in V["carteiras"]:
    frase = unicodedata.normalize("NFKD", " ".join(c["frase"].split()))
    sal = unicodedata.normalize("NFKD", "mnemonic" + c["senha_extra"])
    seed = hashlib.pbkdf2_hmac("sha512", frase.encode("utf-8"), sal.encode("utf-8"), 2048)
    semente = hashlib.sha256(b"capsula_tranca_v1:" + seed).digest()
    igual("carteira: semente de trancar", semente.hex(), c["semente_do_chat"])
    igual("carteira: pública da época", sha(T.chave_da_epoca(semente, c["epoca"]).publica), c["sha256_da_publica_da_epoca"])

if erros:
    print(f"{len(erros)} diferença(s):")
    for e in erros:
        print("  -", e)
    sys.exit(1)
print(f"OK: mistura, Mapa, tabela, ruído, {len(V['chaves'])} chaves (trancar, abrir e pacote mexido), "
      f"épocas e {len(V['carteiras'])} carteiras conferem com vetores_tranca.json.")
print("ESTUDO: isto mostra que a conta é a mesma, não que ela é segura.")
