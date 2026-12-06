#!/usr/bin/env python3
"""
Cápsula, versão 4: tamanhos maiores e chave em POUCAS FOLHAS (2026-12-06).

Duas mudanças sobre a versão 3:

1. TAMANHOS. Três níveis, com as medidas do FrodoKEM (família sem estrutura em blocos):
      nível   matriz privada   volta (q)   ruído   segredo
      640     640 x 8          32.768      2,8     128 bits
      976     976 x 8          65.536      2,3     192 bits
      1344    1344 x 8         65.536      1,4     256 bits

2. POUCAS FOLHAS (pergunta do Carlos: "e se a chave fosse uma folha?").
   - PRIVADA = uma SEMENTE de 32 bytes, que cabe em 3 folhas do Mapa (+2 de conferência).
     A matriz privada inteira é recriada da semente sempre que precisa (SHAKE-256).
   - PÚBLICA de bolso = a IMPRESSÃO DIGITAL da chave pública: 32 bytes, 3 folhas (+2 de conferência).
     A chave pública grande (9.600 a 21.504 bytes) pode ficar em qualquer lugar, sem proteção:
     quem recebe confere se ela bate com as 3 folhas.
   - PROVA DE POSSE: alguém tranca um segredo com a pública; só quem tem as folhas privadas
     consegue devolver o segredo. Prova que conhece as folhas sem mostrá-las.

Uma folha só guarda 93 bits: pouco para impressão digital segura (precisa de 256). Por isso 3 folhas.

ESTUDO. Não é afirmação de segurança nem de ser mais forte que o ML-KEM.

Uso:  python3 capsula_v4.py [RODADAS=50]
"""
import sys, os, time, hashlib, random
import numpy as np
from folha_do_mapa import escreve, le_chave
from folha_do_mapa_v3 import folhas_extras, extras, confere3, estraga

NIVEIS = {640: (15, 2.8, 2, 16), 976: (16, 2.3, 3, 24), 1344: (16, 1.4, 4, 32)}   # log q, ruído, bits por casa, bytes do segredo
NB = 8
dr = lambda n: 9 if n % 9 == 0 else n % 9
MAPA = bytes(dr(i * j) for i in range(10) for j in range(10))
H = lambda *p: hashlib.shake_256(b"|".join(p))

class Capsula:
    def __init__(s, n):
        s.N = n; s.LQ, s.SIGMA, s.BITS, s.LEN = NIVEIS[n]; s.Q = 1 << s.LQ
        fluxo = hashlib.shake_256(b"capsula-v4-%d" % n + MAPA).digest(2 * n * n)
        s.A = (np.frombuffer(fluxo, dtype=">u2").astype(np.int64) & (s.Q - 1)).reshape(n, n)   # tabela pública, Mapa como semente
    def ruidos(s, semente, *formas):
        g = np.random.default_rng(int.from_bytes(semente, "big"))
        return [np.rint(g.normal(0, s.SIGMA, size=f)).astype(np.int64) for f in formas]
    def da_semente(s, semente):
        """a semente (32 bytes) recria tudo: matriz privada, valor de recusa e chave pública"""
        S = np.unpackbits(np.frombuffer(H(b"matriz", semente).digest(s.N * NB // 8), dtype=np.uint8)).astype(np.int64).reshape(s.N, NB)
        B = (s.A @ S + s.ruidos(H(b"ruido", semente).digest(32), (s.N, NB))[0]) % s.Q
        return (S, H(b"recusa", semente).digest(s.LEN), B), B
    def publica_bytes(s, B): return B.astype(">u2").tobytes()
    def digital(s, B): return H(b"digital", b"%d" % s.N, s.publica_bytes(B)).digest(32)
    def monta(s, B, mu):
        g = H(b"g", s.digital(B), mu).digest(32 + s.LEN); semente, k = g[:32], g[32:]
        S1, E1, E2 = s.ruidos(semente, (NB, s.N), (NB, s.N), (NB, NB))
        m = np.array([(int.from_bytes(mu, "big") >> (s.BITS * i)) & ((1 << s.BITS) - 1) for i in range(NB * NB)]).reshape(NB, NB)
        C1 = (S1 @ s.A + E1) % s.Q; C2 = (S1 @ B + E2 + m * (s.Q >> s.BITS)) % s.Q
        return C1.astype(">u2").tobytes() + C2.astype(">u2").tobytes(), k
    def tranca(s, B):
        mu = os.urandom(s.LEN); c, k = s.monta(B, mu)
        return H(b"ss", c, k).digest(s.LEN), c
    def abre(s, priv, c):
        S, recusa, B = priv
        v = np.frombuffer(c, dtype=">u2").astype(np.int64); C1 = v[:NB * s.N].reshape(NB, s.N); C2 = v[NB * s.N:].reshape(NB, NB)
        m = ((((C2 - C1 @ S) % s.Q) + (s.Q >> (s.BITS + 1))) >> (s.LQ - s.BITS)) & ((1 << s.BITS) - 1)
        mu = sum(int(x) << (s.BITS * i) for i, x in enumerate(m.reshape(-1))).to_bytes(s.LEN, "big")
        c2, k = s.monta(B, mu)
        return H(b"ss", c, k if c2 == c else recusa).digest(s.LEN)

def em_folhas(b32):
    f = escreve(b32); return f, folhas_extras(f), [extras(x) for x in f]
def das_folhas(folhas, EX):
    boas = []
    for f, ex in zip(folhas, EX):
        est, g = confere3(f, ex)
        if g is None: return None
        boas.append(g)
    return le_chave(boas, 32)

if __name__ == "__main__":
    R = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    rnd = random.Random(int.from_bytes(os.urandom(8), "big")); todas = [(r, c) for r in range(8) for c in range(8)]
    for n in NIVEIS:
        K = Capsula(n); t0 = time.time(); semente = os.urandom(32); priv, B = K.da_semente(semente); tc = time.time() - t0
        fp, ep, EXp = em_folhas(semente); fd, ed, EXd = em_folhas(K.digital(B))
        print(f"=== nível {n}: segredo de {8*K.LEN} bits ===")
        print(f"   privada: semente de 32 bytes = {len(fp)} folhas + {len(ep)} de conferência (a matriz {n} x 8 é recriada dela)")
        print(f"   pública de bolso: impressão digital = {len(fd)} folhas + {len(ed)} de conferência")
        print(f"   pública grande (fica em qualquer lugar): {B.size * K.LQ // 8} bytes | pacote: {(NB*n+NB*NB) * K.LQ // 8} bytes | criar a chave: {tc*1000:.0f} ms")
        ok = adult = prova = falso = troca = 0; tt = ta = 0.0
        outra_priv, outraB = K.da_semente(os.urandom(32))
        for _ in range(R):
            # folhas privadas com 2 casas estragadas em cada uma -> conserta -> recria a matriz
            sem2 = das_folhas([estraga(f, rnd.sample(todas, 2), rnd) for f in fp], EXp)
            p2 = K.da_semente(sem2)[0] if sem2 is not None else None
            # quem recebe a pública grande confere com as folhas de bolso
            dig = das_folhas([estraga(f, rnd.sample(todas, 1), rnd) for f in fd], EXd)
            troca += K.digital(outraB) != dig                                   # pública trocada por outra: percebe?
            t0 = time.time(); ss, c = K.tranca(B); tt += time.time() - t0       # desafio: tranca um segredo
            if p2 is not None:
                t0 = time.time(); r = K.abre(p2, c); ta += time.time() - t0; ok += r == ss; prova += r == ss
            falso += K.abre(outra_priv, c) == ss                                 # quem não tem as folhas certas passa na prova?
            cx = bytearray(c); cx[rnd.randrange(len(c))] ^= 1 << rnd.randrange(8); adult += K.abre(priv, bytes(cx)) != ss
        print(f"   {R} rodadas:")
        print(f"      folhas privadas com 2 casas estragadas cada -> abriu o pacote : {ok} de {R}   (trancar {tt/R*1000:.0f} ms, abrir {ta/max(ok,1)*1000:.0f} ms)")
        print(f"      prova de posse com as folhas certas                           : passou {prova} de {R}")
        print(f"      prova de posse com folhas de outra chave                      : passou {falso} de {R}")
        print(f"      pública grande trocada por outra                              : percebeu {troca} de {R}")
        print(f"      pacote com 1 bit adulterado                                   : recusou {adult} de {R}\n")
