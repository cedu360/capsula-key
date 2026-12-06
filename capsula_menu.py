#!/usr/bin/env python3
"""
Menu para testar a Cápsula (versão 4) no computador: cria chave, mostra as folhas, faz a prova de posse
e roda as baterias de teste. ESTUDO: não usar para proteger nada de verdade.

Uso:  python3 capsula_menu.py
"""
import os, sys, random, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from folha_do_mapa import mostra
from folha_do_mapa_v3 import estraga
import capsula_v4 as C

def nivel():
    r = input("Nível (1 = 640 / 128 bits, 2 = 976 / 192 bits, 3 = 1344 / 256 bits) [1]: ").strip()
    return {"2": 976, "3": 1344}.get(r, 640)

def minha_chave():
    n = nivel(); K = C.Capsula(n); semente = os.urandom(32); priv, B = K.da_semente(semente)
    fp, ep, EXp = C.em_folhas(semente); fd, ed, EXd = C.em_folhas(K.digital(B))
    print(f"\nChave criada no nível {n}. Pública grande: {B.size * K.LQ // 8} bytes.")
    print("\n=== FOLHAS PRIVADAS (as 3 que guardam a semente; num uso real ninguém mais veria) ===")
    for i, f in enumerate(fp): print(f"\n  folha privada {i + 1}:"); mostra(f)
    print("\n=== FOLHAS PÚBLICAS DE BOLSO (impressão digital da chave pública) ===")
    for i, f in enumerate(fd): print(f"\n  folha pública {i + 1}:"); mostra(f)
    dig = K.digital(B); from folha_regra_do_mapa import escreve as _imp
    print("\n=== NÚMERO FINAL DA CHAVE (o sistema inteiro implodido; é isso que se entrega) ===")
    print(f"  em reinos (100 casas): {''.join(str(v) for f in _imp(dig) for v in f)[:100]}")
    print(f"  em número comum      : {int.from_bytes(dig, 'big')}")
    print("\n--- Prova de posse ---")
    ss, c = K.tranca(B); print(f"  alguém trancou um segredo com a pública : {ss.hex()}")
    print(f"  aberto com as folhas privadas           : {K.abre(priv, c).hex()}   igual: {K.abre(priv, c) == ss}")
    outra, _ = K.da_semente(os.urandom(32)); print(f"  aberto com folhas de OUTRA chave        : {K.abre(outra, c).hex()}   igual: {K.abre(outra, c) == ss}")
    print("\n--- Estragando 2 casas em cada folha privada ---")
    rnd = random.Random(); todas = [(r, q) for r in range(8) for q in range(8)]
    ruins = [estraga(f, rnd.sample(todas, 2), rnd) for f in fp]
    print("  folha privada 1 estragada:"); mostra(ruins[0])
    s2 = C.das_folhas(ruins, EXp)
    if s2 is None: print("  resultado: sem conserto único desta vez; o programa avisou e não devolveu chave errada.")
    else: print(f"  resultado: consertou e voltou para a semente exata: {s2 == semente}; abriu o pacote: {K.abre(K.da_semente(s2)[0], c) == ss}")

def roda(arquivo, *args): subprocess.run([sys.executable, os.path.join(AQUI, arquivo), *args])

while True:
    print("\n==================== CÁPSULA - CHAVE DA MATRIZ (estudo) ====================")
    print(" 1. Criar uma chave, ver as folhas e fazer a prova de posse")
    print(" 2. Bateria completa dos 3 níveis (640, 976, 1344)")
    print(" 3. Teste das folhas: estragar casas e consertar (jogo da velha)")
    print(" 4. Troca de matriz por época (mesmas folhas, mesmo número final)")
    print(" 5. Troca a cada conexão, com conexões falhando e espião")
    print(" 0. Sair")
    op = input("Escolha: ").strip()
    if op == "1": minha_chave()
    elif op == "2": roda("capsula_v4.py", "30")
    elif op == "3": roda("folha_do_mapa_v3.py", "3000")
    elif op == "4": roda("capsula_v6_troca_de_matriz.py", "640", "16")
    elif op == "5": roda("capsula_v7_troca_por_conexao.py", "400", "8")
    elif op == "0": break
