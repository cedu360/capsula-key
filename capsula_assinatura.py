#!/usr/bin/env python3
"""
Capsula: ASSINATURA feita com pais e filhos (2026-12-06).

Uma moeda precisa de assinatura: uma prova que fica gravada e que qualquer um confere depois,
sem conversar com o dono. A troca de segredo da Capsula (capsula_ref.py) não faz isso.

Esta assinatura NÃO usa a mistura com ruído. Ela usa só a mistura de mão única (SHAKE-256),
do jeito mais cauteloso que se conhece: assinaturas de uso único amarradas por uma árvore de
pais e filhos. É a mesma família dos padrões XMSS e LMS.

  - das 3 folhas (a semente) saem muitas chaves de uso único, uma para cada assinatura;
  - cada chave de uso único são 67 correntes: um número secreto misturado 15 vezes seguidas;
  - para assinar, o dono anda cada corrente um tanto de passos, conforme a mensagem;
    quem confere termina de andar a corrente e tem que chegar na ponta pública;
  - as pontas de todas as chaves são as folhas de uma árvore de pais e filhos;
    o TOPO da árvore é o endereço público (32 bytes = 77 algarismos).

Regra de ouro: cada chave de uso único só pode assinar UMA vez. Por isso toda assinatura leva
o número da vez (0, 1, 2, ...) e o dono sempre anda para a próxima, como na troca por conexão.

ESTUDO. Não usar para proteger nada de valor.
Uso:  python3 capsula_assinatura.py
"""
import os, time, hashlib

N, W, L1, L2 = 32, 16, 64, 3; L = L1 + L2
def H(*p): return hashlib.shake_256(b"|".join(p)).digest(N)
b4 = lambda x: x.to_bytes(4, "big")

def corrente(x, de, passos, topo_id, vez, i):
    for j in range(de, de + passos): x = H(b"corrente", topo_id, b4(vez), b4(i), b4(j), x)
    return x
def passos_da_mensagem(resumo):
    d = [v for b in resumo for v in (b >> 4, b & 15)]; falta = sum(W - 1 - v for v in d)     # a soma de conferência impede aumentar os passos
    return d + [(falta >> 8) & 15, (falta >> 4) & 15, falta & 15]
pai = lambda a, b: H(b"pai", a, b)

class Carteira:
    """tudo sai da semente das 3 folhas. altura 8 = 256 assinaturas (aumentável)."""
    def __init__(s, semente, altura=8):
        s.sem = H(b"assinatura", semente); s.h = altura; s.id = H(b"id", s.sem)   # id público: separa as contas de carteiras diferentes
        s.niveis = [[s._ponta(v) for v in range(1 << altura)]]
        while len(s.niveis[-1]) > 1: n = s.niveis[-1]; s.niveis.append([pai(n[i], n[i + 1]) for i in range(0, len(n), 2)])
        s.topo = s.niveis[-1][0]; s.vez = 0
    def _segredo(s, vez, i): return H(b"segredo", s.sem, b4(vez), b4(i))
    def _ponta(s, vez): return H(b"ponta", *[corrente(s._segredo(vez, i), 0, W - 1, s.id, vez, i) for i in range(L)])
    @property
    def endereco(s): return H(b"endereco", s.id, s.topo)
    def assina(s, mensagem):
        vez = s.vez; s.vez += 1                                            # anda SEMPRE, antes de entregar a assinatura
        if vez >= 1 << s.h: raise RuntimeError("acabaram as assinaturas desta carteira")
        d = passos_da_mensagem(H(b"msg", s.endereco, b4(vez), mensagem))
        return {"vez": vez, "id": s.id, "topo": s.topo, "correntes": [corrente(s._segredo(vez, i), 0, d[i], s.id, vez, i) for i in range(L)],
                "caminho": [n[(vez >> k) ^ 1] for k, n in enumerate(s.niveis[:-1])]}

def confere(endereco, mensagem, a):
    try:
        if H(b"endereco", a["id"], a["topo"]) != endereco or len(a["correntes"]) != L: return False
        vez = a["vez"]; d = passos_da_mensagem(H(b"msg", endereco, b4(vez), mensagem))
        x = H(b"ponta", *[corrente(a["correntes"][i], d[i], W - 1 - d[i], a["id"], vez, i) for i in range(L)])
        for k, irmao in enumerate(a["caminho"]): x = pai(irmao, x) if (vez >> k) & 1 else pai(x, irmao)
        return x == a["topo"] and 0 <= vez < (1 << len(a["caminho"]))
    except Exception: return False
tamanho = lambda a: 4 + 2 * N + N * (len(a["correntes"]) + len(a["caminho"]))
def em_bytes(a):
    """a assinatura como uma fila de bytes: vez, id, topo, 67 correntes, caminho."""
    return b4(a["vez"]) + a["id"] + a["topo"] + b"".join(a["correntes"]) + b"".join(a["caminho"])
def de_bytes(b):
    if len(b) < 4 + N * (2 + L) or (len(b) - 4) % N: raise ValueError("assinatura de tamanho errado")
    p = [b[4 + i:4 + i + N] for i in range(0, len(b) - 4, N)]
    return {"vez": int.from_bytes(b[:4], "big"), "id": p[0], "topo": p[1], "correntes": p[2:2 + L], "caminho": p[2 + L:]}

if __name__ == "__main__":
    t0 = time.time(); c = Carteira(os.urandom(32)); tc = time.time() - t0
    msg = b"pagar 10 para Maria"; t0 = time.time(); a = c.assina(msg); ta = time.time() - t0
    t0 = time.time(); ok = confere(c.endereco, msg, a); tv = time.time() - t0
    print(f"carteira com {1 << c.h} assinaturas criada em {tc*1000:.0f} ms | endereço: {int.from_bytes(c.endereco, 'big')}")
    print(f"assinatura: {tamanho(a)} bytes | assinar {ta*1000:.1f} ms | conferir {tv*1000:.1f} ms | confere: {ok}")
    print(f"mensagem trocada ('pagar 99 para Maria')          : {confere(c.endereco, b'pagar 99 para Maria', a)}")
    outro = Carteira(os.urandom(32), 4)
    print(f"assinatura de outra carteira no meu endereço       : {confere(c.endereco, msg, outro.assina(msg))}")
    b = dict(a, correntes=a["correntes"][:5] + [os.urandom(N)] + a["correntes"][6:])
    print(f"assinatura com uma corrente trocada                : {confere(c.endereco, msg, b)}")
    print(f"mesma assinatura apresentada como sendo de outra vez: {confere(c.endereco, msg, dict(a, vez=1))}")
    print(f"assinatura escrita em bytes e lida de volta        : {confere(c.endereco, msg, de_bytes(em_bytes(a)))} ({len(em_bytes(a))} bytes)")
    n = 200; certas = sum(confere(c.endereco, b"m%d" % i, c.assina(b"m%d" % i)) for i in range(n))
    falsas = sum(confere(c.endereco, b"x%d" % i, a) for i in range(n))
    print(f"{n} assinaturas seguidas (vezes 1 a {n}): conferem {certas} | assinatura velha usada em {n} mensagens novas: aceitas {falsas}")
