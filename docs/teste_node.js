// confere que a página (capsula.js) faz a mesma conta que o Python (capsula_ref.py):  node docs/teste_node.js
const C = require("./capsula.js"), P = require("./palavras.js"), v = require("../vetor_de_teste.json");
const eq = (nome, a, b) => { console.log((a === b ? "ok   " : "ERRO ") + nome); if (a !== b) { console.log("   js    :", String(a).slice(0, 90)); console.log("   python:", String(b).slice(0, 90)); process.exitCode = 1; } };
let t = Date.now(); const A = C.tabela(); console.log("tabela pública em", Date.now() - t, "ms");
eq("início da tabela", Array.from(A.slice(0, 8)).join(), v.A_inicio.join());
const sem = C.deHex(v.semente); t = Date.now(); const priv = C.daSemente(sem); console.log("chave em", Date.now() - t, "ms");
eq("número final", C.numeroFinal(priv.B), v.numero_final);
t = Date.now(); const tr = C.tranca(priv.B, C.deHex(v.mu)); console.log("trancar em", Date.now() - t, "ms");
eq("pacote", C.hex(C.H(["teste", tr.pacote], 16)), v.pacote_shake);
eq("segredo de quem trancou", C.hex(tr.segredo), v.segredo);
t = Date.now(); eq("segredo aberto", C.hex(C.abre(priv, tr.pacote).segredo), v.segredo); console.log("abrir em", Date.now() - t, "ms");
const cx = tr.pacote.slice(); cx[77] ^= 4; eq("pacote adulterado", C.hex(C.abre(priv, cx).segredo), v.segredo_pacote_adulterado);
eq("folhas", C.textoDasFolhas(C.cincoFolhas(sem)), v.folhas);
eq("24 palavras", C.emPalavras(sem, P), v.palavras);
eq("palavras -> semente", C.hex(C.dasPalavras(v.palavras, P).semente), v.semente);
eq("24 números", C.emPalavras(sem, P).split(" ").map(w => String(P.indexOf(w) + 1).padStart(4, "0")).join(" "), v.numeros);
eq("palavra trocada é recusada", !!C.dasPalavras(v.palavras.split(" ").map((w, i) => i === 2 ? (w === "zoo" ? "able" : "zoo") : w).join(" "), P).erro, true);
// folhas estragadas
let um = 0, dois = 0, errado = 0; const R = 300, rnd = n => Math.floor(Math.random() * n);
for (let i = 0; i < R; i++) for (const k of [1, 2]) {
  const s = C.sorteia(32), fs = C.cincoFolhas(s);
  for (let f = 0; f < 3; f++) { const usados = new Set(); while (usados.size < k) usados.add(rnd(64));
    for (const p of usados) { const r = p >> 3, c = p & 7, velho = fs[f][r][c]; let novo;
      const reino = ![2, 5].includes(r) && ![2, 5].includes(c), op = reino ? [1, 2, 3, 4, 5, 6, 7, 8, 9] : ([2, 5].includes(r) && [2, 5].includes(c)) ? [3, 6] : (r === 2 || c === 2) ? [3, 6] : [3, 6, 9];
      do novo = op[rnd(op.length)]; while (novo === velho); fs[f][r][c] = novo; } }
  const rec = C.recupera(fs); if (rec.semente) { if (C.hex(rec.semente) === C.hex(s)) (k === 1 ? um++ : dois++); else errado++; }
}
console.log(`folhas: 1 casa estragada em cada -> chave certa ${um}/${R} | 2 casas em cada -> chave certa ${dois}/${R} | chave ERRADA devolvida: ${errado}`);
if (um !== R || errado) process.exitCode = 1;
