#!/usr/bin/env python3
"""
Capsula, versão de REFERÊNCIA (nível 640): a mesma conta em Python e na página (docs/capsula.js).

Igual à capsula_v4 no desenho, com uma diferença: o ruído sai do SHAKE-256 por uma tabela fixa
(como o FrodoKEM faz), e não do gerador do numpy. Assim qualquer linguagem chega nos mesmos números,
e as folhas criadas na página abrem aqui e vice-versa.

ESTUDO. Não usar para proteger nada de valor.
Uso:  python3 capsula_ref.py            (roda uma conferência e grava vetor_de_teste.json)
"""
import os, json, math, hashlib
import numpy as np
from folha_do_mapa import escreve, le_chave
from folha_do_mapa_v3 import folhas_extras, extras, confere3

N, NB, Q, LEN = 640, 8, 1 << 15, 16
dr = lambda n: 9 if n % 9 == 0 else n % 9
MAPA = bytes(dr(i * j) for i in range(10) for j in range(10))
H = lambda *p: hashlib.shake_256(b"|".join(p))

def _tabela_do_ruido(sigma=2.8, bits=15):
    """T[i] = limite (em 2^15) abaixo do qual o tamanho do ruído é <= i; gaussiana arredondada, metade positiva"""
    p = [math.erf((k + .5) / (sigma * math.sqrt(2))) - (math.erf((k - .5) / (sigma * math.sqrt(2))) if k else 0) for k in range(40)]
    p[0] = math.erf(.5 / (sigma * math.sqrt(2)))          # P(|x| arredonda para 0); os outros são P(|x| = k)
    T, ac = [], 0.0
    for k in range(40):
        ac += p[k]; v = round(ac * (1 << bits)) - 1
        if v >= (1 << bits) - 1: break
        T.append(v)
    return T
T_RUIDO = [5712, 16182, 23920, 28530, 30744, 31601, 31869, 31936, 31950, 31953] if False else _tabela_do_ruido()

def ruido(etiqueta, semente, forma):
    n = int(np.prod(forma)); r = np.frombuffer(H(etiqueta, semente).digest(2 * n), dtype=">u2").astype(np.int64)
    t = r >> 1; tam = sum((t > limite).astype(np.int64) for limite in T_RUIDO)
    return (tam * (1 - 2 * (r & 1))).reshape(forma)
def tabela():
    fluxo = hashlib.shake_256(b"capsula-ref-640" + MAPA).digest(2 * N * N)
    return (np.frombuffer(fluxo, dtype=">u2").astype(np.int64) & (Q - 1)).reshape(N, N)
def da_semente(A, semente):
    S = np.unpackbits(np.frombuffer(H(b"matriz", semente).digest(N * NB // 8), dtype=np.uint8)).astype(np.int64).reshape(N, NB)
    B = (A @ S + ruido(b"e", semente, (N, NB))) % Q
    return (S, H(b"recusa", semente).digest(LEN), B), B
u16 = lambda M: M.astype(">u2").tobytes()
digital = lambda B: H(b"digital", u16(B)).digest(32)
def monta(A, B, mu):
    g = H(b"g", digital(B), mu).digest(32 + LEN); sem, k = g[:32], g[32:]
    S1, E1, E2 = ruido(b"s1", sem, (NB, N)), ruido(b"e1", sem, (NB, N)), ruido(b"e2", sem, (NB, NB))
    m = np.array([(int.from_bytes(mu, "big") >> (2 * i)) & 3 for i in range(NB * NB)]).reshape(NB, NB)
    return u16((S1 @ A + E1) % Q) + u16((S1 @ B + E2 + m * (Q >> 2)) % Q), k
def tranca(A, B, mu=None):
    mu = mu or os.urandom(LEN); c, k = monta(A, B, mu)
    return H(b"ss", c, k).digest(LEN), c
def abre(A, priv, c):
    S, recusa, B = priv
    v = np.frombuffer(c, dtype=">u2").astype(np.int64); C1 = v[:NB * N].reshape(NB, N); C2 = v[NB * N:].reshape(NB, NB)
    m = ((((C2 - C1 @ S) % Q) + (Q >> 3)) >> 13) & 3
    mu = sum(int(x) << (2 * i) for i, x in enumerate(m.reshape(-1))).to_bytes(LEN, "big")
    c2, k = monta(A, B, mu)
    return H(b"ss", c, k if c2 == c else recusa).digest(LEN)

def em_folhas(semente):
    f = escreve(semente); return f, folhas_extras(f)
def texto_das_folhas(folhas, ext):
    """o formato de guardar: 5 folhas, 8 linhas de 8 números cada, separadas por linha em branco"""
    return "\n\n".join("\n".join(" ".join(map(str, l)) for l in f) for f in folhas + ext) + "\n"
def confere_ref(f, ex):
    """como a confere3, e ainda trata casa de reino com número impossível (3, 6, 9) como erro de lugar conhecido"""
    KL, REINO = (0, 1, 3, 4, 6, 7), (1, 2, 4, 5, 7, 8)
    ruins = [(r, c) for r in KL for c in KL if f[r][c] not in REINO]
    if not ruins: return confere3(f, ex)
    if len(ruins) > 2: return "irrecuperável", None
    achadas = {}
    for t in range(6 ** len(ruins)):
        g = [l[:] for l in f]; x = t
        for r, c in ruins: g[r][c] = REINO[x % 6]; x //= 6
        est, h = confere3(g, ex)
        if h is not None and est == "ok" or (h is not None and len(ruins) == 1): achadas[str(h)] = h
    return ("consertada", list(achadas.values())[0]) if len(achadas) == 1 else ("irrecuperável", None)
def do_texto(txt):
    g = [[int(x) for x in l.split()] for l in txt.strip().splitlines() if l.strip()]
    fs = [g[i:i + 8] for i in range(0, len(g), 8)]; folhas, ext = fs[:3], fs[3:5]
    d = [[1, 2, 4, 5, 7, 8].index(f[r][c]) for f in ext for r in (0, 1, 3, 4, 6, 7) for c in (0, 1, 3, 4, 6, 7)]
    boas = []
    for i, f in enumerate(folhas):
        est, h = confere_ref(f, d[15 * i:15 * i + 15])
        if h is None: return None
        boas.append(h)
    return le_chave(boas, 32)

PALAVRAS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "palavras.txt")).read().split()   # lista pública do BIP39 em inglês
def em_palavras(semente):
    """32 bytes + 1 byte de conferência (SHAKE-256) = 264 bits = 24 palavras de 11 bits. Mesmo formato do BIP39, conferência própria."""
    n = int.from_bytes(semente + H(b"palavras", semente).digest(1), "big")
    return " ".join(PALAVRAS[(n >> (11 * (23 - i))) & 2047] for i in range(24))
def em_numeros(semente):
    """as mesmas 24 posições, só com números inteiros de 1 a 2048 (não dependem de idioma)"""
    return " ".join("%04d" % (PALAVRAS.index(p) + 1) for p in em_palavras(semente).split())
def dos_numeros(texto):
    n = texto.split()
    if len(n) != 24 or any(not x.isdigit() or not 1 <= int(x) <= 2048 for x in n): return None
    return das_palavras(" ".join(PALAVRAS[int(x) - 1] for x in n))
def das_palavras(frase):
    p = frase.lower().split()
    if len(p) != 24 or any(x not in PALAVRAS for x in p): return None
    n = 0
    for x in p: n = (n << 11) | PALAVRAS.index(x)
    b = n.to_bytes(33, "big")
    return b[:32] if H(b"palavras", b[:32]).digest(1) == b[32:] else None

if __name__ == "__main__":
    A = tabela(); print("tabela do ruído:", T_RUIDO)
    semente = bytes(range(32)); priv, B = da_semente(A, semente); mu = bytes(range(100, 116))
    ss, c = tranca(A, B, mu); folhas, ext = em_folhas(semente); txt = texto_das_folhas(folhas, ext)
    frase = em_palavras(semente)
    assert abre(A, priv, c) == ss and do_texto(txt) == semente and das_palavras(frase) == semente
    assert das_palavras(frase.replace(frase.split()[5], "zoo", 1)) is None and dos_numeros(em_numeros(semente)) == semente
    ok = 0
    for _ in range(200):
        s = os.urandom(32); p, b = da_semente(A, s); x, y = tranca(A, b); ok += abre(A, p, y) == x
    cx = bytearray(c); cx[77] ^= 4
    vetor = {"semente": semente.hex(), "tabela_ruido": T_RUIDO, "A_inicio": [int(x) for x in A[0][:8]],
             "numero_final": str(int.from_bytes(digital(B), "big")), "digital": digital(B).hex(), "mu": mu.hex(),
             "pacote_shake": H(b"teste", c).digest(16).hex(), "segredo": ss.hex(),
             "segredo_pacote_adulterado": abre(A, priv, bytes(cx)).hex(), "folhas": txt, "palavras": frase, "numeros": em_numeros(semente)}
    json.dump(vetor, open("vetor_de_teste.json", "w"), indent=1, ensure_ascii=False)
    print("24 números do vetor :", em_numeros(semente)); print("24 palavras do vetor:", frase)
    print(f"200 chaves sorteadas: abriu {ok} de 200 | número final do vetor: {vetor['numero_final']}\nfolhas do vetor:\n{txt}")
