#!/usr/bin/env python3
"""
Folha com a REGRA EXATA do Mapa dos 9 Reinos: implodir e abrir (2026-12-06).

Observação do Carlos: no Mapa, o caminho é a soma dos reinos vizinhos, e as bordas se anulam.
  caminho 3 (ida)   = soma das 2 casas de reino à esquerda (ou acima)        -> raiz digital
  caminho 6 (volta) = soma das 4 casas de reino à direita (ou abaixo)        -> raiz digital
  pilar             = a mesma regra aplicada nos próprios caminhos
No Mapa verdadeiro as casas 4 e 5 somam 9 (zero), então a volta é só 7 + 8, como o Carlos viu.

IMPLODIR = arrancar as fileiras 3, 6 e os pilares: sobram só as 36 casas de reino.
ABRIR    = recalcular as 28 casas arrancadas a partir dos reinos.

Testes:
  1. o próprio Mapa: implode e abre de volta idêntico?
  2. folhas da chave (reinos sorteados): implode e abre idêntico? a chave volta exata?
  3. casas estragadas na folha aberta: percebe? conserta?

Embalagem contra erro, não segredo.
Uso:  python3 folha_regra_do_mapa.py [TESTES=3000]
"""
import sys, os, random, math
dr = lambda n: 9 if n % 9 == 0 else n % 9
REINO = [1, 2, 4, 5, 7, 8]; KL = [0, 1, 3, 4, 6, 7]; IDA, VOLTA = 2, 5

def implode(f): return [f[r][c] for r in KL for c in KL]
def abre(reinos):
    f = [[0] * 8 for _ in range(8)]
    for n, v in enumerate(reinos): f[KL[n // 6]][KL[n % 6]] = v
    for r in KL:
        f[r][IDA] = dr(f[r][0] + f[r][1]); f[r][VOLTA] = dr(f[r][3] + f[r][4] + f[r][6] + f[r][7])
    for c in range(8):
        f[IDA][c] = dr(f[0][c] + f[1][c]); f[VOLTA][c] = dr(f[3][c] + f[4][c] + f[6][c] + f[7][c])
    return f
def mostra(f):
    for r in range(8):
        print("    " + " ".join(f"{f[r][c]}" + (" |" if c in (1, 2, 4, 5) else "") for c in range(8)))
        if r in (1, 2, 4, 5): print("    " + "-" * 23)
FORA = [(r, c) for r in range(8) for c in range(8) if r not in KL or c not in KL]

def confere(f):
    """devolve (estado, folha certa ou None)"""
    reinos = implode(f)
    if all(v in REINO for v in reinos):
        E = abre(reinos); dif = [p for p in FORA if f[p[0]][p[1]] != E[p[0]][p[1]]]
        if not dif: return "ok", E
        if len(dif) == 1: return "caminho consertado", E          # só uma casa de caminho/pilar errada
    achados = []
    for n in range(36):                                            # uma casa de reino errada?
        for v in REINO:
            if v != reinos[n]:
                g = reinos[:]; g[n] = v
                if all(x in REINO for x in g):
                    E = abre(g)
                    if all(f[r][c] == E[r][c] for r, c in FORA): achados.append(E)
    return ("reino consertado", achados[0]) if len(achados) == 1 else ("irrecuperável", None)

def escreve(chave):
    n = int.from_bytes(chave, "big"); q = math.ceil(len(chave) * 8 / math.log2(6)); d = []
    for _ in range(q): n, r = divmod(n, 6); d.append(REINO[r])
    d += [REINO[0]] * (-len(d) % 36)
    return [d[i:i + 36] for i in range(0, len(d), 36)]            # já sai IMPLODIDA: só reinos
def le_chave(implodidas, tamanho):
    n = 0
    for v in reversed([x for f in implodidas for x in f]): n = n * 6 + REINO.index(v)
    return n.to_bytes(tamanho, "big")

if __name__ == "__main__":
    T = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rnd = random.Random(int.from_bytes(os.urandom(8), "big"))
    mapa = [[dr(i * j) for j in range(1, 9)] for i in range(1, 9)]
    print("1. O MAPA ORIGINAL (miolo 8 x 8)"); mostra(mapa)
    imp = implode(mapa); print(f"\n   implodido (só os reinos, 36 casas): {''.join(map(str, imp))}")
    print(f"   aberto de volta é idêntico ao Mapa: {abre(imp) == mapa}")
    print(f"   cada linha do Mapa soma 9 (zero): {all(dr(sum(l)) == 9 for l in mapa)}")

    semente = os.urandom(32); folhas = escreve(semente)
    print(f"\n2. CHAVE: semente de 32 bytes -> {len(folhas)} folhas implodidas de 36 casas ({36 * len(folhas)} casas) | abertas: {64 * len(folhas)} casas")
    print(f"   volta para a semente exata: {le_chave(folhas, 32) == semente}")
    print(f"   implodir(abrir(folha)) devolve a mesma folha: {all(implode(abre(f)) == f for f in folhas)}")
    print(f"\n   folha 1 implodida: {''.join(map(str, folhas[0]))}\n   folha 1 aberta:"); mostra(abre(folhas[0]))
    A = abre(folhas[0]); vals = sorted({A[r][c] for r, c in FORA})
    print(f"   números que apareceram nos caminhos e pilares desta folha: {vals}")

    print(f"\n3. CASAS ESTRAGADAS NA FOLHA ABERTA ({T} testes por linha)")
    print("   casas estragadas | percebeu | devolveu a certa | conserto ERRADO")
    todas = [(r, c) for r in range(8) for c in range(8)]
    for k in (1, 2, 3):
        viu = cons = err = 0
        for _ in range(T):
            f = abre([rnd.choice(REINO) for _ in range(36)]); g = [l[:] for l in f]
            for r, c in rnd.sample(todas, k):
                g[r][c] = rnd.choice([v for v in (REINO if r in KL and c in KL else range(1, 10)) if v != g[r][c]])
            est, h = confere(g); viu += est != "ok"; cons += h == f; err += h is not None and h != f
        print(f"   {k:16} | {viu:8} | {cons:16} | {err:14}")
