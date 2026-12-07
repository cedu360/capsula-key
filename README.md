# Capsula

**Capsula** (em português, Cápsula; o nome técnico é escrito sem acento) é um **modelo de criptografia** em estudo, criado por Carlos Eduardo (cedu360). O RSA e as curvas elípticas, que protegem quase tudo hoje, caem diante de um computador quântico grande (algoritmo de Shor). A Capsula foi desenhada para não depender desse tipo de conta. Ela tem três peças:

- **Assinar**: árvores de pais e filhos, feitas só com a mistura SHAKE-256 (seção 6.1).
- **Trancar e abrir**: uma chave de matriz com ruído, sem blocos, cuja tabela pública nasce do **Mapa dos 9 Reinos** (seções 2 a 6).
- **Guardar**: a **tríade de árvores**, três pontas secretas com uma árvore de assinatura inteira em cada ramo e os topos num centro público (`triade_capsula.py`). Na rede de teste, o endereço de cada carteira sai desse centro, e as três pontas saem das 24 palavras.

A moeda CEDUCOIN e a sua rede de teste são construídas com esse modelo. Resistir a Shor e a Grover é o objetivo do desenho, não um resultado provado.

> **Aviso importante.** Isto é um **estudo**. Não foi analisado por especialistas em criptografia, o código é Python didático e **não deve ser usado para proteger nada de valor**. Este documento não afirma que o sistema é seguro, nem que resiste a computador quântico, nem que é mais forte que qualquer padrão. Ele descreve o desenho, o que foi testado e o que falta, para que outras pessoas possam examinar.

## Página para testar

**https://cedu360.github.io/capsula-key/**

A pasta `docs/` é uma página que roda inteira no navegador (GitHub Pages): apresenta o projeto como está hoje, mostra o Mapa, cria uma chave, mostra as folhas, guarda em três formatos (24 números, folhas ou 24 palavras) e testa de novo, com conserto e prova de posse. Nada é enviado para servidor nenhum. A página no ar é servida pela branch `gh-pages`, que leva uma cópia de `docs/`.

## O projeto hoje (dezembro de 2026)

A primeira aplicação do modelo é uma rede de teste com moeda própria:

- **A moeda**: a CEDUCOIN roda numa blockchain própria, em rede de teste. As moedas não têm valor.
- **A assinatura da moeda**: só com a mistura SHAKE-256, sem curva elíptica e **sem contador**. Chave pública de 32 bytes, assinatura de 49.925 bytes. Segue o desenho da família SPHINCS+, que o NIST padronizou como SLH-DSA (FIPS 205), com formato próprio. Não é o padrão e não passou por revisão de especialista. É a que está em `capsula_assinatura.py` (seção 6.1), que substituiu o experimento antigo com contador.
- **A carteira**: 24 palavras. As chaves são calculadas no aparelho de quem usa. Existe no site da rede e num app para Android em versão beta.
- **Os nós**: a rede foi feita para outras pessoas rodarem nós. Hoje há um validador, e a meta é chegar a quatro.

Site da rede de teste: **https://no-capsula-production.up.railway.app**

Explicação da carteira, passo a passo e com figuras: **https://no-capsula-production.up.railway.app/carteira.html**

Página técnica, conta por conta, para refazer e conferir: **https://cedu360.github.io/capsula-key/tecnica.html**

O que continua valendo neste repositório é a chave de trancar e abrir guardada em folhas do Mapa, descrita abaixo. Ela não é a chave que assina na moeda. Na rede de teste, a mesma conta (nível 640, com a matriz trocada a cada 7 dias) tranca as mensagens entre carteiras; as transações e os blocos não passam por ela.

## 1. A ideia em uma página

- A pessoa guarda **3 folhas** no formato do Mapa dos 9 Reinos. Elas são o único segredo.
- A pessoa entrega **1 número final** de 77 algarismos.
- Todo o resto é público: o Mapa, as regras, a chave pública grande.
- Com as 3 folhas a pessoa **abre segredos** trancados para ela e **prova que é ela**, sem mostrar as folhas.
- A matriz por trás da chave **troca a cada época ou a cada conexão**, sem a pessoa trocar de folhas nem de número final.
- As folhas **se consertam** se algumas casas forem copiadas errado.

## 2. O Mapa dos 9 Reinos

O Mapa é a tabuada reduzida pela raiz digital: a casa da linha `i`, coluna `j` vale `i x j`, somando os algarismos até sobrar um (o 9 faz o papel do zero).

```
1 2 | 3 | 4 5 | 6 | 7 8
2 4 | 6 | 8 1 | 3 | 5 7
-----------------------
3 6 | 9 | 3 6 | 9 | 3 6
-----------------------
4 8 | 3 | 7 2 | 6 | 1 5
5 1 | 6 | 2 7 | 3 | 8 4
-----------------------
6 3 | 9 | 6 3 | 9 | 6 3
-----------------------
7 5 | 3 | 1 8 | 6 | 4 2
8 7 | 6 | 5 4 | 3 | 2 1
```

Propriedades observadas por Carlos e conferidas por programa:

- **9 sub-reinos** (blocos 2 x 2), com os números 1, 2, 4, 5, 7, 8.
- **Caminhos**: as fileiras 3 e 6 separam os reinos. O 3 é a ida, o 6 é a volta (3 + 6 = 9).
- **4 pilares**: os quatro 9 centrais, nos cruzamentos dos caminhos.
- **O caminho é a soma dos vizinhos**: a coluna 3 é a soma das colunas 1 e 2; a coluna 6 é a soma das colunas 7 e 8; as colunas 4 e 5 somam 9. Cada linha inteira soma 9. "As bordas se anulam."
- **Implosão**: tirando os caminhos e os pilares sobram 36 casas, e o Mapa inteiro se refaz a partir delas.
- **Espelho**: a metade de baixo é a de cima lida ao contrário; um quadrante refaz o Mapa inteiro.
- **Jogo da velha**: a grade dos caminhos é a do jogo da velha; "três em linha" vira conferência.
- **Andares**: um número maior que 9 volta para a mesma casa, um andar acima. O Mapa mostra a casa e esconde o andar.

**O que o Mapa faz no sistema**: formato das folhas, conferência contra erro e semente da tabela pública. **O que ele não faz**: ele não é a parte que dificulta a quebra. Tudo que dependia só de somas e raízes digitais foi forjado em menos de 1 segundo nos testes iniciais.

## 3. A parte que dificulta a quebra

É a mesma ideia do andar escondido, em tamanho grande, com ruído. Pertence à família conhecida como LWE (Regev, 2005), na versão **sem estrutura em blocos**, com as medidas do FrodoKEM:

| Nível | Matriz privada | Volta (q) | Ruído | Segredo | Chave pública | Pacote |
|---|---|---|---|---|---|---|
| 640 | 640 x 8 bits | 32.768 | 2,8 | 128 bits | 9.600 B | 9.720 B |
| 976 | 976 x 8 bits | 65.536 | 2,3 | 192 bits | 15.616 B | 15.744 B |
| 1344 | 1344 x 8 bits | 65.536 | 1,4 | 256 bits | 21.504 B | 21.632 B |

- **Tabela pública `A`**: gerada por SHAKE-256 com o Mapa dos 9 Reinos como semente.
- **Privada `S`**: matriz de bits. **Pública `B = A·S + ruído`**, com volta em `q`.
- **Trancar**: quem tem `B` gera um pacote e um segredo. **Abrir**: quem tem `S` recupera o segredo.
- **Segredo espalhado** e **pacote conferido** (transformação de Fujisaki-Okamoto com recusa implícita): pacote adulterado ou matriz com 1 bit errado dão um segredo sem relação com o verdadeiro.

Escolha registrada: **não usar** a estrutura de blocos que giram do ML-KEM. A chave pública fica cerca de 12 vezes maior e não depende da aposta extra de que essa estrutura não ajuda o atacante.

**Sobre computador quântico**: a mistura com ruído é a família de problema para a qual hoje não se conhece ataque quântico eficiente, e por isso os padrões novos a usam. A Capsula é uma **candidata em estudo** nessa família; chamá-la de pós-quântica como fato depende de análise de especialistas, que ainda não houve.

**Diferenças em relação à família estudada, que são riscos em aberto**: a privada em bits (em vez de números pequenos sorteados), o ruído gerado de forma simplificada nas versões 4, 6 e 7 (a versão de referência usa tabela fixa sobre SHAKE-256), e nenhuma proteção contra vazamento por tempo de execução.

## 4. A chave em folhas

- **Privada**: uma semente de 32 bytes, escrita em 3 folhas 8 x 8 do Mapa (mais 2 de conferência). A matriz inteira é recriada da semente.
- **Número final**: a impressão digital (SHAKE-256) da chave pública, ou o topo da árvore de pais e filhos quando há épocas. 32 bytes = 77 algarismos = 100 casas de reino.
- **Conferência das folhas**:
  - caminhos 3 e 6 conferem as linhas deitadas e em pé; pilares valem 9;
  - diagonais do jogo da velha e um número de conferência final em folhas extras;
  - resultado: 1 casa estragada por folha é consertada sempre; 2 casas, em 99,8% dos casos; acima disso o programa avisa e não devolve folha errada (0 consertos errados em 20.000 testes).
- **Folha com a regra exata do Mapa** (caminho = soma dos vizinhos): o Mapa implodido abre de volta idêntico; a folha pode ser guardada só com os reinos (36 casas).

### Três formas de guardar a mesma chave

- **Folhas**: 3 da chave e 2 de conferência. São as únicas que se consertam.
- **24 números**: inteiros de 1 a 2048, na ordem. É a forma principal: não depende de idioma. São 256 bits da semente mais 8 bits de conferência (SHAKE-256), divididos em 24 pedaços de 11 bits. Número errado ou fora de ordem é percebido, não consertado.
- **24 palavras em inglês**: os mesmos 24 números, cada um trocado pela palavra de mesma posição na lista pública do BIP39 em inglês. O formato é o do BIP39, mas a conferência é própria, então **não é intercambiável** com carteiras BIP39. (A carteira da moeda, seção 6.1, usa outras 24 palavras, estas sim BIP-39 padrão.)

## 5. Prova de posse

Alguém tranca um segredo com a chave pública; só quem tem as 3 folhas devolve o segredo. Nos testes: com as folhas certas passa sempre; com folhas de outra chave, nunca. Exige ida e volta. **Não é assinatura.**

## 6. A matriz troca, a chave da pessoa não

- **Épocas**: semente da época = SHAKE-256(semente das folhas, número da época). Cada época tem matriz e chave pública novas; metade das casas muda, como em sorteio novo.
- **Pais e filhos**: as impressões digitais das chaves públicas de todas as épocas são as folhas de uma árvore; cada par gera um pai, até sobrar o número final. Quem recebe a pública de uma época sobe a árvore e confere.
- **Troca a cada conexão**: o dono usa uma época nova a cada tentativa; quem confere aceita uma janela de 8 à frente e nunca uma época velha. Fora da janela há **reencontro** com prova dobrada.
- Simulação com 5%, 30%, 60% e 90% de pedidos perdidos: o dono nunca foi recusado. Conexões antigas repetidas por um espião: nenhuma aceita.
- A chave pública de uma época futura só deve ser publicada quando a época começar.

## 6.1 Assinatura sem contador (a mesma da moeda de teste)

A prova de posse da seção 5 precisa de ida e volta: alguém manda um desafio e o dono responde. Para um registro público (um pagamento gravado em blocos, por exemplo) é preciso uma **assinatura**: uma prova que fica escrita e que qualquer pessoa confere depois, sozinha.

`capsula_assinatura.py` é uma cópia do arquivo que assina na rede de teste da moeda Capsula (usuários, operador e validadores). Ela **não usa a mistura com ruído** nem as folhas do Mapa: usa só a mistura de mão única (SHAKE-256), com o desenho da família SPHINCS+ (padronizada pelo NIST como SLH-DSA), escrito com rótulos próprios. **Não é o padrão SLH-DSA**: os bytes são outros e uma assinatura daqui não confere lá.

Como funciona, em quatro peças: correntes de uso único; árvores de pais e filhos empilhadas em camadas; a folha de cada assinatura **sorteada a partir da própria mensagem**; e, na folha de baixo, uma floresta pequena que aguenta ser repetida algumas vezes. Por causa do sorteio, **não existe contador**: nada para guardar entre uma assinatura e outra, e a mesma carteira pode assinar em dois aparelhos ao mesmo tempo. O formato exato, byte a byte, está em [`ASSINATURA.md`](ASSINATURA.md).

| | nível forte (o da moeda) |
|---|---|
| Chave pública | 32 bytes |
| Endereço | `CAPS` + 40 algarismos hexadecimais |
| Assinatura | 49.925 bytes |
| Assinar / conferir | cerca de 0,3 s / 0,01 s em Python |
| Assinaturas por carteira | sem limite prático (folhas sorteadas entre 2^68) |

Há também os níveis `media` (35.717 bytes) e `rapida` (17.125 bytes), que a moeda não usa.

Na moeda, a semente da assinatura sai das **24 palavras BIP-39 padrão** da carteira: `sha256("capsula_auth_v1:" + seed BIP-39)`. Essas 24 palavras são outra coisa que as 24 palavras da seção 4 (que guardam a chave do Mapa, com conferência própria). As 3 folhas do Mapa ainda não são uma forma de entrar na carteira da moeda.

Para conferir: `python3 capsula_assinatura.py` cria uma chave, assina, confere e mostra que mensagem trocada, assinatura com um bit trocado e chave de outra carteira são recusadas. `python3 conferir_assinatura.py` refaz as 13 assinaturas de `vetores_assinatura.json` (os mesmos vetores da moeda) e compara byte a byte.

Limites que precisam ser ditos:

- A assinatura é cerca de 780 vezes maior que uma Ed25519 (64 bytes). Esse é o custo de depender só de mistura de mão única.
- Sem revisão de especialista, em Python, sem tempo constante.
- A versão anterior, publicada aqui até 2026-12-07, era outra: uma árvore só, 2.468 bytes, 256 assinaturas por carteira e **contador da vez** (assinar duas coisas com a mesma vez entregava pedaços da chave). Ela foi trocada por esta. O histórico do Git guarda a antiga.
- A moeda é de teste, as moedas não têm valor, e nada aqui deve proteger valor real.

## 7. O que foi testado e o que não foi

**Testado (funcionamento)**: assinar e conferir nos três níveis da assinatura, contra vetores fixos; trancar e abrir nos três níveis; recusa de pacote adulterado; detecção de chave pública trocada; conserto das folhas; implosão do Mapa; épocas; troca por conexão com falhas.

**Não testado ou não feito**:

- Nenhuma análise de segurança por especialista.
- Nenhum ataque nos tamanhos reais da parte com ruído.
- Um teste de ataque combinado ao desenho antigo (ponto + lacre) não foi executado.
- A assinatura (seção 6.1) só tem testes de funcionamento e vetores; nenhum ataque foi feito contra ela.
- O código não tem tempo constante nem gerador de ruído adequado para uso real.

## 8. O que foi tentado e descartado

- **Ponto HTRFS (somas, raízes digitais, quadrantes) como chave pública**: forjado em menos de 1 segundo, até com 1.024 bits.
- **Lacre de soma com pesos (família SIS)**: resistiu aos ataques testados a partir de 8 somas, mas ficou de lado quando o desenho passou para a mistura com ruído.
- **Estrutura em blocos que giram (a do ML-KEM)**: funciona e reduz a chave pública para 768 bytes, mas foi deixada de lado por decisão do autor.
- **Esconder as regras do Mapa**: não protege. O sistema parte do princípio de que tudo é público, menos as 3 folhas.

## 9. Como rodar

Precisa de Python 3. O `numpy` só é usado pelo menu e pelos estudos antigos (`capsula_ref.py`, `capsula_v4.py` a `v7`); a assinatura, a chave de trancar da rede e a tríade rodam só com a biblioteca padrão.

```
pip install numpy
python3 capsula_menu.py
```

No Windows, dois cliques em `Capsula - Testar Chave.bat`.

| Arquivo | O que faz |
|---|---|
| `capsula_ref.py` | **versão de referência** (nível 640): ruído tirado do SHAKE-256 por tabela fixa, folhas, 24 palavras; grava `vetor_de_teste.json` |
| `docs/` | a página; `docs/capsula.js` faz a mesma conta da referência (`node docs/teste_node.js` confere contra o vetor) |
| `palavras.txt` | lista pública do BIP39 em inglês |
| `capsula_menu.py` | menu: criar chave, ver folhas e número final, prova de posse, baterias |
| `capsula_v4.py` | a chave nos três níveis, semente em folhas, impressão digital |
| `capsula_v6_troca_de_matriz.py` | épocas e árvore de pais e filhos |
| `capsula_v7_troca_por_conexao.py` | troca a cada conexão, janela e reencontro |
| `capsula_assinatura.py` | assinatura sem contador, a mesma da moeda de teste (`python3 capsula_assinatura.py` faz uma demonstração) |
| `conferir_assinatura.py`, `vetores_assinatura.json` | confere a assinatura byte a byte contra os vetores da moeda |
| `ASSINATURA.md` | formato exato da assinatura, para outra linguagem |
| `capsula_tranca.py` | a chave de trancar como roda na rede de teste: nível 640, só biblioteca padrão, com a troca de matriz a cada 7 dias |
| `TRANCA.md`, `vetores_tranca.json`, `conferir_tranca.py` | formato exato da chave de trancar e das mensagens entre carteiras, vetores e conferência |
| `triade_capsula.py` | tríade de árvores, como a rede de teste usa: `python3 triade_capsula.py` monta, assina com duas pontas e confere |
| `TRIADE.md` | formato exato da tríade na rede: das 24 palavras ao centro, ao endereço e à assinatura |
| `vetores_triade_rede.json`, `conferir_triade.py` | respostas certas da tríade e o programa que confere: `python3 conferir_triade.py` |
| `folha_do_mapa.py`, `_v2.py`, `_v3.py` | folhas com caminhos, número de conferência e diagonais |
| `folha_regra_do_mapa.py` | folha com a regra exata do Mapa, implodir e abrir |

## 10. Autoria e créditos

- **Mapa dos 9 Reinos, pais e filhos, HTRFS, folhas, caminhos, pilares, jogo da velha, implosão, épocas e troca por conexão**: ideias de Carlos Eduardo (cedu360).
- **Lista de palavras**: BIP39, inglês.
- **Mistura com ruído (LWE)**: Oded Regev, 2005. **Medidas dos níveis**: FrodoKEM. **Pacote conferido**: Fujisaki e Okamoto. **Árvore de pais e filhos sobre impressões digitais**: conhecida na literatura como árvore de Merkle. **SHAKE-256**: padrão SHA-3.
- Programas e testes escritos com ajuda de IA (Claude), a pedido e sob direção do autor.

Quem encontrar um erro ou um ataque: abra uma issue. É exatamente para isso que este estudo está público.
