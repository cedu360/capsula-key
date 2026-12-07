# Assinatura da Capsula (sem contador): formato exato

Para quem vai escrever a mesma conta em outra linguagem. A referência é
`capsula_assinatura.py` (cópia do arquivo que roda na rede de teste da moeda);
`vetores_assinatura.json` tem as respostas certas e `python3 conferir_assinatura.py`
confere a referência contra elas. Na moeda, o navegador e os apps Android e iOS
chegam nos mesmos bytes.

ESTUDO: desenho e código sem revisão de especialista. Rede de teste, moedas sem valor.

## Peças

- `M(x, t)` = SHAKE-256 de `x` com saída de `t` bytes.
- `rot(r)` = 1 byte com o tamanho do rótulo, depois o rótulo em ASCII. Ex.: `rot("pai")` = `03 70 61 69`.
- `ender(camada, arvore, tipo, x, y, z)` = 22 bytes: camada (1), árvore (8), tipo (1), x (4), y (4), z (4). Inteiros com o byte mais alto primeiro. A árvore passa de 2^53: use inteiro de 64 bits sem sinal.
- Tipos: 0 corrente, 1 ponta, 2 pai, 3 segredo da floresta, 4 folha da floresta, 5 pai da floresta, 6 topo da floresta.

## Níveis

| nome | n | h | d | a | k | cabeçalho (hex) | assinatura |
|---|---|---|---|---|---|---|---|
| rapida | 16 | 66 | 22 | 6 | 33 | `1042160621` | 17.125 B |
| media | 24 | 66 | 22 | 8 | 33 | `1842160821` | 35.717 B |
| **forte** (o da rede) | 32 | 68 | 17 | 9 | 35 | `2044110923` | 49.925 B |

`hl = h / d` (altura de cada árvore de um andar). `correntes = 2n + 3`. `cab` = os 5 bytes `n h d a k`.
Só estes três conferem. As carteiras, o operador e os validadores usam o **forte**.

## Chave

Entrada: `semente` de 32 bytes (na carteira: `sha256("capsula_auth_v1:" + seed BIP39)`).

```
ident   = M(rot("id") | semente, n)
topo    = topo da árvore (camada d-1, árvore 0)        (ver "Árvore")
publica = M(rot("endereco") | cab | ident | topo, 32)
endereço = "CAPS" + 40 primeiros hex de sha256("capsula_endereco_v3:" | publica)
```

## Correntes (uso único), W = 16

```
segredo(camada, arvore, folha, i) = M(rot("segredo") | ident | ender(camada, arvore, 0, folha, i, 0) | semente, n)
passo j (de 0 a 14):   v[j+1] = M(rot("corrente") | ident | ender(camada, arvore, 0, folha, i, j) | v[j], n)
ponta da folha = M(rot("ponta") | ident | ender(camada, arvore, 1, folha, 0, 0) | v15 da corrente 0 | ... | v15 da corrente 2n+2, n)
```

`passos(dados de n bytes)`: os 2n algarismos de 4 bits (o alto de cada byte primeiro) e mais 3:
`s = soma de (15 - algarismo)`; acrescenta `(s >> 8) & 15`, `(s >> 4) & 15`, `s & 15`.

## Árvore de um andar (2^hl folhas)

```
pai = M(rot("pai") | ident | ender(camada, arvore, 2, altura, indice_do_pai, 0) | esquerdo | direito, n)
```

`altura` = 0 para os pais das folhas, 1 para os de cima, e assim por diante. O caminho de uma folha são
os `hl` irmãos, de baixo para cima.

## Floresta (k árvores de 2^a segredos), sempre com camada 0

```
fsegredo(t, i) = M(rot("fsegredo") | ident | ender(0, arvore, 3, folha, t, i) | semente, n)
ffolha(t, i)   = M(rot("ffolha")   | ident | ender(0, arvore, 4, folha, t, i) | fsegredo(t, i), n)
fpai           = M(rot("fpai")     | ident | ender(0, arvore, 5, folha, t*64 + altura, indice_do_pai) | esquerdo | direito, n)
ftopo          = M(rot("fraiz")    | ident | ender(0, arvore, 6, folha, 0, 0) | topo da árvore 0 | ... | topo da árvore k-1, n)
```

## Assinar `msg`

```
R  = M(rot("sorteio") | semente | ident | msg, n)
md = M(rot("msg") | cab | R | ident | topo | msg, ceil(k*a/8) + ceil(h/8))
```

- Os primeiros `k*a` bits de `md` (do bit mais alto para o mais baixo) são `k` índices de `a` bits: o segredo escolhido em cada árvore da floresta.
- Os últimos `ceil(h/8)` bytes de `md`, como inteiro, ficam só com os `h` bits de baixo: `lugar`. `folha = lugar & (2^hl - 1)`, `arvore = lugar >> hl`.

Assinatura, na ordem:

```
cab (5) | ident (n) | topo (n) | R (n)
para t de 0 a k-1:   fsegredo(t, indice[t]) (n) | os a irmãos do caminho, de baixo para cima (a*n)
raiz = ftopo
para camada de 0 a d-1:
    p = passos(raiz)
    para i de 0 a 2n+2:  o valor da corrente i depois de p[i] passos (n)
    os hl irmãos do caminho da folha nesta árvore (hl*n)
    raiz  = topo desta árvore
    folha = arvore & (2^hl - 1);  arvore = arvore >> hl
```

A mesma mensagem dá sempre a mesma assinatura. Não há contador nem nada para guardar.

## Conferir

Ler `cab` (tem de ser um dos três níveis) e o tamanho exato. Conferir que
`M(rot("endereco") | cab | ident | topo, 32)` é a chave pública. Refazer `md`, subir a floresta a partir
dos segredos mostrados (irmão à direita quando o índice é par), terminar cada corrente com `15 - p[i]`
passos a partir do passo `p[i]`, subir cada árvore, e no fim a raiz tem de ser igual a `topo`.

## Endereço e carteira (na moeda)

- Endereço: `"CAPS" + primeiros 40 hex de sha256("capsula_endereco_v3:" + chave pública)`.
- Semente da carteira: `sha256("capsula_auth_v1:" + seed)`, onde `seed` são os 64 bytes
  do BIP-39 padrão (24 palavras em inglês, PBKDF2-HMAC-SHA512, 2048 rodadas).
