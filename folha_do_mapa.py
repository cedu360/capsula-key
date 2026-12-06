#!/usr/bin/env python3
"""
A chave escrita em FOLHAS no formato do Mapa dos 9 Reinos, com conferência (2026-12-06).

Ideia do Carlos: os reinos carregam, o 3 é o caminho de ida, o 6 é o de volta, o 9 é o pilar.

Cada folha é uma grade 8 x 8 (o miolo do Mapa). Linhas e colunas 3 e 6 são os caminhos:

      1 2 | 3 | 4 5 | 6 | 7 8
  1   R R | i | R R | v | R R        R = casa de reino: guarda a chave, só com 1, 2, 4, 5, 7, 8
  2   R R | i | R R | v | R R        i = caminho de ida   (coluna/linha 3): vale 3 ou 6
  3   i i | 9 | i i | 9 | i i        v = caminho de volta (coluna/linha 6): vale 3, 6 ou 9
  4   R R | i | R R | v | R R        9 = pilar: sempre 9, marca a grade
  ...

Os 6 números de reino formam dois grupos de 3: {1, 4, 7} e {2, 5, 8}. Cada casa tem, então,
um GRUPO (qual dos dois) e uma POSIÇÃO dentro do grupo (primeiro, segundo ou terceiro).
  ida   de uma linha/coluna = quantas casas dela são do segundo grupo: par -> 3, ímpar -> 6
  volta de uma linha/coluna = soma das posições, resto por 3: 0 -> 9, 1 -> 3, 2 -> 6
Uma casa de reino errada faz falhar a conferência da sua linha E da sua coluna: o cruzamento
aponta a casa, e o tamanho da falha diz qual era o número certo. Conserta sozinho.

Cada folha leva 36 casas de reino = 93 bits. NÃO esconde nada: é embalagem contra erro, não segredo.

Uso:  python3 folha_do_mapa.py [TESTES=2000]
"""
import sys, os, random, math
REINO = [1, 2, 4, 5, 7, 8]                      # índice 0..5 ; grupo = índice % 2 ; posição = índice // 2
KL = [0, 1, 3, 4, 6, 7]                         # linhas/colunas de reino (contando de 0); 2 e 5 são os caminhos
IDA, VOLTA = 2, 5
V3 = {0: 9, 1: 3, 2: 6}; V3i = {9: 0, 3: 1, 6: 2}

def monta(idx36):
    """36 índices (0..5) -> folha 8x8 com caminhos e pilares"""
    f = [[0] * 8 for _ in range(8)]
    for n, i in enumerate(idx36): f[KL[n // 6]][KL[n % 6]] = REINO[i]
    for p in (IDA, VOLTA):
        for q in (IDA, VOLTA): f[p][q] = 9
    for k in KL:
        lin = [REINO.index(f[k][c]) for c in KL]; col = [REINO.index(f[r][k]) for r in KL]
        f[k][IDA] = 6 if sum(i % 2 for i in lin) % 2 else 3;  f[k][VOLTA] = V3[sum(i // 2 for i in lin) % 3]
        f[IDA][k] = 6 if sum(i % 2 for i in col) % 2 else 3;  f[VOLTA][k] = V3[sum(i // 2 for i in col) % 3]
    return f

def falhas(f):
    """para cada linha e coluna de reino: (diferença de grupo, diferença de posição) entre o caminho e as casas"""
    def d(casas, ida, volta):
        if any(v not in REINO for v in casas) or ida not in (3, 6) or volta not in V3i: return (9, 9)   # casa impossível
        ix = [REINO.index(v) for v in casas]
        return ((sum(i % 2 for i in ix) - (ida == 6)) % 2, (sum(i // 2 for i in ix) - V3i[volta]) % 3)
    L = {k: d([f[k][c] for c in KL], f[k][IDA], f[k][VOLTA]) for k in KL}
    C = {k: d([f[r][k] for r in KL], f[IDA][k], f[VOLTA][k]) for k in KL}
    return L, C

def confere(f):
    """devolve (estado, folha consertada ou None). estados: ok, consertada, caminho, pilar, irrecuperável"""
    f = [l[:] for l in f]
    if any(f[p][q] != 9 for p in (IDA, VOLTA) for q in (IDA, VOLTA)):
        for p in (IDA, VOLTA):
            for q in (IDA, VOLTA): f[p][q] = 9
        L, C = falhas(f)
        return ("pilar", f) if not any(v != (0, 0) for v in list(L.values()) + list(C.values())) else ("irrecuperável", None)
    L, C = falhas(f)
    fl = [k for k in KL if L[k] != (0, 0)]; fc = [k for k in KL if C[k] != (0, 0)]
    if not fl and not fc: return "ok", f
    if len(fl) == 1 and len(fc) == 1:                                   # uma casa de reino errada: cruzamento
        r, c = fl[0], fc[0]
        for v in REINO:
            g = [l[:] for l in f]; g[r][c] = v; L2, C2 = falhas(g)
            if L2[r] == (0, 0) and C2[c] == (0, 0): return "consertada", g
        return "irrecuperável", None
    if len(fl) + len(fc) == 1: return "caminho", monta(le(f))            # erro só num caminho: refaz os caminhos
    return "irrecuperável", None

le = lambda f: [REINO.index(f[r][c]) for r in KL for c in KL]

def escreve(chave):
    n = int.from_bytes(chave, "big"); q = math.ceil(len(chave) * 8 / math.log2(6)); d = []
    for _ in range(q): n, r = divmod(n, 6); d.append(r)
    d += [0] * (-len(d) % 36)
    return [monta(d[i:i + 36]) for i in range(0, len(d), 36)]
def le_chave(folhas, tamanho):
    d = [i for f in folhas for i in le(f)]; n = 0
    for i in reversed(d): n = n * 6 + i
    return n.to_bytes(tamanho, "big")
def mostra(f):
    for r in range(8):
        print("    " + " ".join(f"{f[r][c]}" + (" |" if c in (1, 2, 4, 5) else "") for c in range(8)))
        if r in (1, 2, 4, 5): print("    " + "-" * 23)

if __name__ == "__main__":
    T = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rnd = random.Random(int.from_bytes(os.urandom(8), "big"))
    chave = os.urandom(640); folhas = escreve(chave)
    print(f"chave privada de {len(chave)} bytes -> {len(folhas)} folhas de 8 x 8 ({36} casas de reino, 24 de caminho e 4 pilares em cada)")
    print(f"volta para a chave exata: {le_chave(folhas, 640) == chave}\n\nfolha 1:"); mostra(folhas[0])
    def estraga(f, quais):
        g = [l[:] for l in f]
        for r, c in quais:
            if r in KL and c in KL:  g[r][c] = rnd.choice([v for v in REINO if v != g[r][c]])
            elif g[r][c] == 9 and r in (IDA, VOLTA) and c in (IDA, VOLTA): g[r][c] = rnd.choice([3, 6])
            else: g[r][c] = rnd.choice([v for v in ((3, 6) if IDA in (r, c) and VOLTA not in (r, c) else (3, 6, 9)) if v != g[r][c]])
        return g
    todas = [(r, c) for r in range(8) for c in range(8)]
    cont = {}
    for _ in range(T):
        f = rnd.choice(folhas); r, c = rnd.choice(todas); tipo = "reino" if r in KL and c in KL else ("pilar" if r not in KL and c not in KL else "caminho")
        est, g = confere(estraga(f, [(r, c)])); cont.setdefault(tipo, [0, 0, 0]); cont[tipo][0] += 1
        cont[tipo][1] += est != "ok"; cont[tipo][2] += g == f
    print(f"\n1 casa estragada por folha ({T} testes):")
    for tipo, (n, viu, cons) in sorted(cont.items()): print(f"   casa de {tipo:8}: {n:5} testes | percebeu {viu:5} | devolveu a folha certa {cons:5}")
    for k in (2, 3):
        viu = errou = cons = 0
        for _ in range(T):
            f = rnd.choice(folhas); est, g = confere(estraga(f, rnd.sample(todas, k)))
            viu += est != "ok"; cons += g == f; errou += (g is not None and g != f)
        print(f"{k} casas estragadas na mesma folha ({T} testes): percebeu {viu} | devolveu a certa {cons} | devolveu uma folha ERRADA achando que consertou {errou}")
