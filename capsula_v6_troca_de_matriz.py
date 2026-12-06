#!/usr/bin/env python3
"""
Cápsula, versão 6: a MATRIZ MUDA, a chave de quem a tem NÃO (2026-12-06).

Ideia do Carlos: o sistema trocar a matriz sem a pessoa trocar de chave.

Como:
  - a pessoa continua com as MESMAS 3 folhas (a semente).
  - para cada ÉPOCA (0, 1, 2, ...) a semente gera uma matriz privada nova e uma pública nova:
        semente da época = mistura de mão única (semente das folhas, número da época)
  - o NÚMERO FINAL da pessoa também não muda: ele é o topo de uma árvore de pais e filhos
    feita com as impressões digitais das chaves públicas de TODAS as épocas (aqui 16).
    Quem recebe a pública de uma época confere com o número final subindo a árvore (4 passos).

O que isso dá:
  - cada matriz fica exposta pouco tempo;
  - se uma matriz de uma época for descoberta, ela não revela a semente nem as outras épocas;
  - ninguém precisa avisar ninguém da troca: o número final já cobre todas as épocas.

Limite honesto: quem ataca esse tipo de chave trabalha escondido, só com a chave pública; o sistema
não "sente" o ataque. Por isso a troca é por calendário (época), não por alarme.
ESTUDO. Nenhuma afirmação de segurança.

Uso:  python3 capsula_v6_troca_de_matriz.py [NIVEL=640] [EPOCAS=16]
"""
import sys, os
import numpy as np
from capsula_v4 import Capsula, H, em_folhas, das_folhas

def semente_da_epoca(semente, t): return H(b"epoca", semente, b"%d" % t).digest(32)
pai = lambda a, b: H(b"pai", a, b).digest(32)
def arvore(folhas):
    """pais e filhos: cada pai é a mistura dos seus dois filhos, até sobrar um"""
    niveis = [folhas]
    while len(niveis[-1]) > 1: n = niveis[-1]; niveis.append([pai(n[i], n[i + 1]) for i in range(0, len(n), 2)])
    return niveis
def caminho(niveis, t): return [n[(t >> i) ^ 1] for i, n in enumerate(niveis[:-1])]
def sobe(digital, t, cam):
    for i, irmao in enumerate(cam): digital = pai(irmao, digital) if (t >> i) & 1 else pai(digital, irmao)
    return digital

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 640; E = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    K = Capsula(n); semente = os.urandom(32); fp, ep, EXp = em_folhas(semente)
    chaves = [K.da_semente(semente_da_epoca(semente, t)) for t in range(E)]
    niveis = arvore([K.digital(B) for _, B in chaves]); final = niveis[-1][0]
    print(f"nível {n}, {E} épocas | a pessoa guarda {len(fp)} folhas (+{len(ep)} de conferência), sempre as mesmas")
    print(f"número final (não muda): {int.from_bytes(final, 'big')}\n")
    S0 = chaves[0][0][0]
    print("época | casas da matriz diferentes da época 0 | pública confere com o número final | abriu com as folhas | abriu com a matriz de outra época")
    tudo = True
    for t in range(E):
        priv, B = chaves[t]; cam = caminho(niveis, t)
        confere = sobe(K.digital(B), t, cam) == final
        sem2 = das_folhas(fp, EXp); priv2, _ = K.da_semente(semente_da_epoca(sem2, t))        # só com as folhas + número da época
        ss, c = K.tranca(B); abriu = K.abre(priv2, c) == ss
        outra = K.abre(chaves[(t + 1) % E][0], c) == ss
        dif = int((priv[0] != S0).sum()); tudo &= confere and abriu and not outra
        print(f"{t:5} | {dif:5} de {n * 8} | {str(confere):5} | {str(abriu):5} | {outra}")
    falsaB = K.da_semente(os.urandom(32))[1]
    print(f"\npública falsa na época 3 confere com o número final: {sobe(K.digital(falsaB), 3, caminho(niveis, 3)) == final}")
    print(f"pública da época 5 apresentada como época 6 confere: {sobe(K.digital(chaves[5][1]), 6, caminho(niveis, 6)) == final}")
    print(f"tamanho da prova de que a pública da época pertence ao número final: {32 * (len(niveis) - 1)} bytes")
    print(f"tudo certo em todas as épocas: {tudo}")
