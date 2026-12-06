#!/usr/bin/env python3
"""
Folhas do Mapa, versão 3: as linhas do JOGO DA VELHA (2026-12-06).

Ideia do Carlos: a grade da folha é a do jogo da velha; "três em linha" confere.
Antes a folha conferia as linhas deitadas e em pé. Aqui entram também as DIAGONAIS:
cada casa de reino passa a ser vista por 4 linhas (deitada, em pé, diagonal que desce,
diagonal que sobe; as diagonais dão a volta na borda, 6 de cada tipo).
Com isso a folha conserta até 2 casas estragadas, não só 1.

  - deitadas e em pé: conferidas pelos caminhos 3 (ida) e 6 (volta) da própria folha
  - diagonais: 12 casas de conferência por folha, em folhas extras
  - número de conferência final (versão 2): 3 casas por folha, nas mesmas folhas extras
  - pilares: sempre 9; pilar estragado é consertado direto

Conserto: procura o menor estrago (1 casa, depois 2) que explica todas as linhas que falharam.
Só aceita se a explicação for única E o número de conferência final bater.
Sem SHA-256. Embalagem contra erro, não segredo. O teste estraga só as folhas da chave.

Uso:  python3 folha_do_mapa_v3.py [TESTES=5000]
"""
import sys, os, random
import numpy as np
from folha_do_mapa import escreve, le_chave, monta, REINO, KL, IDA, VOLTA, V3, V3i
from folha_do_mapa_v2 import numero

MOD = np.array([2, 3] * 24)                                  # 24 linhas x (grupo, posição)
def linhas_da_casa(r, c): return (r, 6 + c, 12 + (r - c) % 6, 18 + (r + c) % 6)   # deitada, em pé, desce, sobe

def somas(idx):
    """as 24 conferências (grupo, posição) calculadas das 36 casas de reino"""
    s = np.zeros(48, dtype=np.int64)
    for n, i in enumerate(idx):
        for l in linhas_da_casa(n // 6, n % 6): s[2 * l] += i % 2; s[2 * l + 1] += i // 2
    return s % MOD
def extras(f):
    """o que vai para as folhas extras: 12 diagonais (uma casa cada) + número final (3 casas)"""
    idx = [REINO.index(f[r][c]) for r in KL for c in KL]; s = somas(idx); c = numero(f)
    return [int(s[2 * l] + 2 * s[2 * l + 1]) for l in range(12, 24)] + [c // 36, c // 6 % 6, c % 6]
def folhas_extras(folhas):
    d = [x for f in folhas for x in extras(f)]; d += [0] * (-len(d) % 36)
    return [monta(d[i:i + 36]) for i in range(0, len(d), 36)]

# estragos elementares e a marca que cada um deixa nas 24 linhas
ELEM = []
def _marca(pares):
    v = np.zeros(48, dtype=np.int64)
    for pos, val in pares: v[pos] = val
    return v
for n in range(36):
    for dg in (0, 1):
        for dp in (0, 1, 2):
            if dg or dp:
                ls = linhas_da_casa(n // 6, n % 6)
                ELEM.append((("reino", n, dg, dp), _marca([(2 * l, dg) for l in ls] + [(2 * l + 1, dp) for l in ls])))
for l in range(12):                                           # casa de caminho: mexe só na conferência da própria linha
    ELEM.append((("ida", l, 1, 0), _marca([(2 * l, 1)])))
    for dp in (1, 2): ELEM.append((("volta", l, 0, dp), _marca([(2 * l + 1, dp)])))
MARCAS = np.array([m for _, m in ELEM]); TAB = {m.tobytes(): k for k, (_, m) in enumerate(ELEM)}

def confere3(f, ex):
    """ex = as 15 casas extras desta folha. devolve (estado, folha consertada ou None)"""
    f = [l[:] for l in f]; pilar = False
    for p in (IDA, VOLTA):
        for q in (IDA, VOLTA):
            if f[p][q] != 9: f[p][q] = 9; pilar = True
    if any(f[r][c] not in REINO for r in KL for c in KL): return "irrecuperável", None
    idx = [REINO.index(f[r][c]) for r in KL for c in KL]
    guard = np.zeros(48, dtype=np.int64)
    for j, k in enumerate(KL):
        guard[2 * j] = f[k][IDA] == 6;          guard[2 * j + 1] = V3i.get(f[k][VOLTA], 0)
        guard[2 * (6 + j)] = f[IDA][k] == 6;    guard[2 * (6 + j) + 1] = V3i.get(f[VOLTA][k], 0)
    for j in range(12): guard[2 * (12 + j)] = ex[j] % 2; guard[2 * (12 + j) + 1] = ex[j] // 2
    S = (somas(idx) - guard) % MOD
    def aplica(erros):
        g = idx[:]
        for k in erros:
            (tipo, n, dg, dp), _ = ELEM[k]
            if tipo == "reino": i = g[n]; g[n] = ((i % 2 - dg) % 2) + 2 * ((i // 2 - dp) % 3)
        return monta(g)                                       # monta refaz os caminhos certos
    achados = []
    if not S.any(): achados = [()]
    elif S.tobytes() in TAB: achados = [(TAB[S.tobytes()],)]
    else:
        R = (S - MARCAS) % MOD; vistos = set()
        for a in range(len(ELEM)):
            b = TAB.get(R[a].tobytes())
            if b is not None and ELEM[a][0][:2] != ELEM[b][0][:2]: vistos.add(tuple(sorted((a, b))))
        achados = list(vistos)
    if len(achados) != 1: return "irrecuperável", None
    g = aplica(achados[0]); c = ex[12] * 36 + ex[13] * 6 + ex[14]
    if numero(g) != c: return "irrecuperável", None
    return ("ok" if not achados[0] and not pilar else "consertada"), g

def estraga(f, quais, rnd):
    g = [l[:] for l in f]
    for r, c in quais:
        if r in KL and c in KL:  g[r][c] = rnd.choice([v for v in REINO if v != g[r][c]])
        elif r in (IDA, VOLTA) and c in (IDA, VOLTA): g[r][c] = rnd.choice([3, 6])
        else: g[r][c] = rnd.choice([v for v in ((3, 6) if IDA in (r, c) else (3, 6, 9)) if v != g[r][c]])
    return g

if __name__ == "__main__":
    T = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    rnd = random.Random(int.from_bytes(os.urandom(8), "big"))
    chave = os.urandom(640); folhas = escreve(chave); ext = folhas_extras(folhas); EX = [extras(f) for f in folhas]
    print(f"chave de 640 bytes -> {len(folhas)} folhas da chave + {len(ext)} folhas extras = {len(folhas) + len(ext)} folhas")
    print(f"volta para a chave exata: {le_chave(folhas, 640) == chave}\n\n{T} testes para cada linha:")
    print("casas estragadas | percebeu | devolveu a certa | conserto ERRADO")
    todas = [(r, c) for r in range(8) for c in range(8)]
    for k in (1, 2, 3, 4):
        viu = cons = err = 0
        for _ in range(T):
            j = rnd.randrange(len(folhas)); f = folhas[j]; est, g = confere3(estraga(f, rnd.sample(todas, k), rnd), EX[j])
            viu += est != "ok"; cons += g == f; err += g is not None and g != f
        print(f"{k:16} | {viu:8} | {cons:16} | {err:14}")
