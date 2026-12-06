#!/usr/bin/env python3
"""
Cápsula, versão 7: TROCA A CADA CONEXÃO verdadeira (2026-12-06).

Ideia do Carlos: a pessoa conectou, provou que é ela, a matriz troca. E a dúvida dele:
"às vezes pode dar um problema de conexão e a pessoa perdeu o acesso".

Regras (em cima da versão 6, épocas + árvore de pais e filhos):
  - o DONO usa uma época nova a cada tentativa de conexão, mesmo que a tentativa falhe.
  - o CONFERENTE guarda o número da última época aceita. Aceita qualquer época NOVA dentro de uma
    JANELA à frente (aqui 8) e nunca aceita época igual ou mais velha.
  - em cada conexão: o dono mostra a pública da época + o caminho na árvore; o conferente confere
    com o número final, tranca um segredo, o dono abre com as folhas e devolve.
Assim, conexão perdida não tira o acesso: o dono fica alguns passos à frente e a janela alcança.
E pacote antigo gravado por um espião não serve: a época dele já passou.

REENCONTRO: se o dono ficar à frente além da janela (muitas conexões perdidas seguidas), o conferente
não recusa de vez: pede PROVA DOBRADA, em duas épocas seguidas (t e t+1). Passando nas duas, ele pula
para lá. Como tudo sai das 3 folhas, o dono nunca perde a chave, só o passo.

Simulação: muitas conexões, com falha sorteada, em vários níveis de conexão ruim, e um espião.
ESTUDO. Nenhuma afirmação de segurança.

Uso:  python3 capsula_v7_troca_por_conexao.py [CONEXOES=400] [JANELA=8]
"""
import sys, os, random
from capsula_v4 import Capsula, em_folhas
from capsula_v6_troca_de_matriz import semente_da_epoca, arvore, caminho, sobe

if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 400; W = int(sys.argv[2]) if len(sys.argv) > 2 else 8; E = 4096
    rnd = random.Random(int.from_bytes(os.urandom(8), "big"))
    K = Capsula(640); semente = os.urandom(32)
    chaves = [K.da_semente(semente_da_epoca(semente, t)) for t in range(E)]
    niveis = arvore([K.digital(B) for _, B in chaves]); final = niveis[-1][0]
    print(f"{E} épocas das mesmas 3 folhas | prova por conexão: {32 * (len(niveis) - 1)} bytes | janela: {W} | {N} tentativas por linha\n")

    def prova(t, priv):
        """a pública da época t pertence ao número final E quem está do outro lado abre o segredo"""
        B = chaves[t][1]
        if sobe(K.digital(B), t, caminho(niveis, t)) != final: return False
        ss, c = K.tranca(B); return K.abre(priv(t), c) == ss
    class Conferente:
        def __init__(s): s.ultima = -1
        def conecta(s, t, priv):
            """devolve ('normal' | 'reencontro' | None, épocas gastas)"""
            if t <= s.ultima or t + 1 >= E: return None, 0                 # época velha ou repetida: nunca
            if t <= s.ultima + W:
                if prova(t, priv): s.ultima = t; return "normal", 1
                return None, 0
            if prova(t, priv) and prova(t + 1, priv): s.ultima = t + 1; return "reencontro", 2   # fora da janela: prova dobrada
            return None, 0
    do_dono = lambda t: chaves[t][0]

    print("conexão ruim | pedidos perdidos | aceitas normais | reencontros | RECUSAS ao dono | maior distância | épocas gastas")
    for P in (0.05, 0.30, 0.60, 0.90):
        C = Conferente(); dono = 0; perd = ok = re = rec = dist = 0
        for _ in range(N):
            t = dono; dono += 1
            if rnd.random() < P: perd += 1; continue
            dist = max(dist, t - C.ultima)
            como, gastas = C.conecta(t, do_dono)
            if como == "normal": ok += 1
            elif como == "reencontro": re += 1; dono = t + 2
            else: rec += 1
        print(f"{P:11.0%} | {perd:16} | {ok:15} | {re:11} | {rec:15} | {dist:15} | {dono:5}")

    C = Conferente(); usadas = []
    for t in range(0, 60, 3): C.conecta(t, do_dono); usadas.append(t)
    antes = C.ultima
    print(f"\nespião (não tem as folhas; conhece tudo que passou pela rede e as matrizes NÃO, só as públicas):")
    print(f"   repetindo {len(usadas)} conexões antigas                      : aceitas {sum(C.conecta(t, do_dono)[0] is not None for t in usadas[:-1])}")
    falso = lambda t: chaves[0][0]                                           # ele só consegue responder com uma matriz que não é a da época
    print(f"   tentando a próxima época sem a matriz certa        : {'ACEITA' if C.conecta(C.ultima + 1, falso)[0] else 'recusada'}")
    print(f"   tentando forçar um reencontro lá na frente         : {'ACEITO' if C.conecta(C.ultima + 500, falso)[0] else 'recusado'}")
    print(f"   depois das tentativas dele, o conferente andou     : {C.ultima - antes} épocas (o dono não é atrapalhado)")
    print(f"   dono de verdade conecta em seguida                 : {C.conecta(C.ultima + 1, do_dono)[0]}")
