#!/usr/bin/env python3
"""
Folhas do Mapa, versão 2: conferência final da folha inteira (2026-12-06).

Na versão 1 (folha_do_mapa.py), 2 casas estragadas na mesma folha às vezes viravam um
"conserto errado" (74 em 2.000). Aqui cada folha ganha um NÚMERO DE CONFERÊNCIA de 3 casas
de reino (0 a 215), calculado passando por todas as 36 casas em ordem:
      c = (c * 31 + casa + 1)  resto por 216
Os números de conferência ficam em folhas extras, no mesmo formato do Mapa.
Depois de qualquer conserto, a folha só é aceita se o número de conferência bater.
Uma única casa de reino errada SEMPRE muda o número (31 não divide com 216, diferença de 1 a 5).

Sem SHA-256. Continua sendo embalagem contra erro, não segredo.
Neste teste só as folhas da chave são estragadas, não as folhas de conferência.

Uso:  python3 folha_do_mapa_v2.py [TESTES=20000]
"""
import sys, os, random
from folha_do_mapa import escreve, le_chave, le, monta, confere, REINO, KL, IDA, VOLTA

def numero(f):
    c = 0
    for i in le(f): c = (c * 31 + i + 1) % 216
    return c
def folhas_de_conferencia(folhas):
    d = []
    for f in folhas: c = numero(f); d += [c // 36, c // 6 % 6, c % 6]
    d += [0] * (-len(d) % 36)
    return [monta(d[i:i + 36]) for i in range(0, len(d), 36)]
def numeros_guardados(conf, n):
    d = [i for f in conf for i in le(f)]
    return [d[3 * k] * 36 + d[3 * k + 1] * 6 + d[3 * k + 2] for k in range(n)]
def confere2(f, guardado):
    est, g = confere(f)
    if g is not None and numero(g) != guardado: return "irrecuperável", None
    return est, g

if __name__ == "__main__":
    T = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    rnd = random.Random(int.from_bytes(os.urandom(8), "big"))
    chave = os.urandom(640); folhas = escreve(chave); conf = folhas_de_conferencia(folhas); nums = numeros_guardados(conf, len(folhas))
    print(f"chave de 640 bytes -> {len(folhas)} folhas da chave + {len(conf)} folhas de conferência = {len(folhas) + len(conf)} folhas")
    print(f"volta para a chave exata: {le_chave(folhas, 640) == chave} | números de conferência relidos certos: {nums == [numero(f) for f in folhas]}")
    def estraga(f, quais):
        g = [l[:] for l in f]
        for r, c in quais:
            if r in KL and c in KL:  g[r][c] = rnd.choice([v for v in REINO if v != g[r][c]])
            elif r in (IDA, VOLTA) and c in (IDA, VOLTA): g[r][c] = rnd.choice([3, 6])
            else: g[r][c] = rnd.choice([v for v in ((3, 6) if IDA in (r, c) else (3, 6, 9)) if v != g[r][c]])
        return g
    todas = [(r, c) for r in range(8) for c in range(8)]
    print(f"\n{T} testes para cada linha:")
    print("casas estragadas | percebeu | devolveu a certa | conserto ERRADO v1 | conserto ERRADO v2")
    for k in (1, 2, 3, 4):
        viu = cons = e1 = e2 = 0
        for _ in range(T):
            j = rnd.randrange(len(folhas)); f = folhas[j]; ruim = estraga(f, rnd.sample(todas, k))
            _, g1 = confere(ruim); est, g2 = confere2(ruim, nums[j])
            viu += est != "ok"; cons += g2 == f; e1 += g1 is not None and g1 != f; e2 += g2 is not None and g2 != f
        print(f"{k:16} | {viu:8} | {cons:16} | {e1:18} | {e2:18}")
