/* Capsula, versão de referência (nível 640) em JavaScript. Faz a mesma conta de capsula_ref.py.
   ESTUDO: não usar para proteger nada de valor. */
(function (raiz) {
  "use strict";
  // ---------- SHAKE-256 ----------
  var RC = ["0x1", "0x8082", "0x800000000000808a", "0x8000000080008000", "0x808b", "0x80000001", "0x8000000080008081", "0x8000000000008009", "0x8a", "0x88", "0x80008009", "0x8000000a", "0x8000808b", "0x800000000000008b", "0x8000000000008089", "0x8000000000008003", "0x8000000000008002", "0x8000000000000080", "0x800a", "0x800000008000000a", "0x8000000080008081", "0x8000000000008080", "0x80000001", "0x8000000080008008"].map(BigInt);
  var ROT = [0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39, 41, 45, 15, 21, 8, 18, 2, 61, 56, 14].map(BigInt);
  var M64 = (1n << 64n) - 1n;
  function keccak(s) {
    var C = new Array(5), B = new Array(25), x, y, r, d;
    for (r = 0; r < 24; r++) {
      for (x = 0; x < 5; x++) C[x] = s[x] ^ s[x + 5] ^ s[x + 10] ^ s[x + 15] ^ s[x + 20];
      for (x = 0; x < 5; x++) {
        var c1 = C[(x + 1) % 5]; d = C[(x + 4) % 5] ^ (((c1 << 1n) | (c1 >> 63n)) & M64);
        for (y = 0; y < 25; y += 5) s[x + y] ^= d;
      }
      for (x = 0; x < 5; x++) for (y = 0; y < 5; y++) {
        var v = s[x + 5 * y], k = ROT[x + 5 * y];
        B[y + 5 * ((2 * x + 3 * y) % 5)] = k === 0n ? v : ((v << k) | (v >> (64n - k))) & M64;
      }
      for (y = 0; y < 25; y += 5) for (x = 0; x < 5; x++) s[x + y] = B[x + y] ^ ((~B[(x + 1) % 5 + y] & M64) & B[(x + 2) % 5 + y]);
      s[0] ^= RC[r];
    }
  }
  function shake256(dados, tam) {
    var taxa = 136, n = dados.length, blocos = Math.floor(n / taxa) + 1, buf = new Uint8Array(blocos * taxa);
    buf.set(dados); buf[n] ^= 0x1f; buf[buf.length - 1] ^= 0x80;
    var dv = new DataView(buf.buffer), s = new Array(25).fill(0n), i, b;
    for (b = 0; b < blocos; b++) { for (i = 0; i < 17; i++) s[i] ^= dv.getBigUint64(b * taxa + 8 * i, true); keccak(s); }
    var nb = Math.ceil(tam / taxa), sai = new Uint8Array(nb * taxa), ds = new DataView(sai.buffer);
    for (b = 0; b < nb; b++) { if (b) keccak(s); for (i = 0; i < 17; i++) ds.setBigUint64(b * taxa + 8 * i, s[i], true); }
    return sai.subarray(0, tam);
  }
  var txt = function (t) { return new TextEncoder().encode(t); };
  function junta(partes, sep) {
    var tot = 0, i; for (i = 0; i < partes.length; i++) tot += partes[i].length + (i && sep ? 1 : 0);
    var r = new Uint8Array(tot), p = 0;
    for (i = 0; i < partes.length; i++) { if (i && sep) r[p++] = 124; r.set(partes[i], p); p += partes[i].length; }
    return r;
  }
  function H(partes, tam) { return shake256(junta(partes.map(function (x) { return typeof x === "string" ? txt(x) : x; }), true), tam); }
  var hex = function (b) { return Array.from(b, function (x) { return x.toString(16).padStart(2, "0"); }).join(""); };
  var deHex = function (h) { var r = new Uint8Array(h.length / 2); for (var i = 0; i < r.length; i++) r[i] = parseInt(h.substr(2 * i, 2), 16); return r; };
  function sorteia(n) { var r = new Uint8Array(n); (raiz.crypto || require("crypto").webcrypto).getRandomValues(r); return r; }

  // ---------- a chave (mistura com volta em 32.768 e ruído) ----------
  var N = 640, NB = 8, Q = 32768, LEN = 16;
  var dr = function (n) { return n % 9 === 0 ? 9 : n % 9; };
  var MAPA = new Uint8Array(100); for (var i = 0; i < 10; i++) for (var j = 0; j < 10; j++) MAPA[10 * i + j] = dr(i * j);
  var T_RUIDO = [4643, 13363, 20579, 25843, 29227, 31145, 32103, 32525, 32688, 32744, 32761, 32766];
  function u16(b) { var r = new Int32Array(b.length / 2); for (var i = 0; i < r.length; i++) r[i] = (b[2 * i] << 8) | b[2 * i + 1]; return r; }
  function bytes16(M) { var r = new Uint8Array(2 * M.length); for (var i = 0; i < M.length; i++) { r[2 * i] = M[i] >> 8; r[2 * i + 1] = M[i] & 255; } return r; }
  var _A = null;
  function tabela() {
    if (!_A) { _A = u16(shake256(junta([txt("capsula-ref-640"), MAPA], false), 2 * N * N)); for (var i = 0; i < _A.length; i++) _A[i] &= Q - 1; }
    return _A;
  }
  function ruido(etiqueta, semente, n) {
    var r = u16(H([etiqueta, semente], 2 * n)), e = new Int32Array(n);
    for (var i = 0; i < n; i++) { var t = r[i] >> 1, tam = 0; for (var k = 0; k < T_RUIDO.length; k++) if (t > T_RUIDO[k]) tam++; e[i] = (r[i] & 1) ? -tam : tam; }
    return e;
  }
  var mod = function (x, m) { return ((x % m) + m) % m; };
  function daSemente(semente) {
    var A = tabela(), sb = H(["matriz", semente], N * NB / 8), S = new Uint8Array(N * NB), i, j, k;
    for (i = 0; i < N * NB; i++) S[i] = (sb[i >> 3] >> (7 - (i & 7))) & 1;
    var B = ruido("e", semente, N * NB);
    for (i = 0; i < N; i++) for (k = 0; k < N; k++) { var a = A[i * N + k]; for (j = 0; j < NB; j++) if (S[k * NB + j]) B[i * NB + j] += a; }
    for (i = 0; i < B.length; i++) B[i] = mod(B[i], Q);
    return { S: S, recusa: H(["recusa", semente], LEN), B: B };
  }
  function digital(B) { return H(["digital", bytes16(B)], 32); }
  function numeroFinal(B) { return BigInt("0x" + hex(digital(B))).toString(); }
  function monta(B, mu) {
    var A = tabela(), g = H(["g", digital(B), mu], 32 + LEN), sem = g.subarray(0, 32), k = g.subarray(32);
    var S1 = ruido("s1", sem, NB * N), C1 = ruido("e1", sem, NB * N), C2 = ruido("e2", sem, NB * NB), i, j, x;
    for (i = 0; i < NB; i++) for (x = 0; x < N; x++) {
      var s = S1[i * N + x]; if (!s) continue;
      for (j = 0; j < N; j++) C1[i * N + j] += s * A[x * N + j];
      for (j = 0; j < NB; j++) C2[i * NB + j] += s * B[x * NB + j];
    }
    for (i = 0; i < NB * NB; i++) C2[i] += ((mu[15 - (i >> 2)] >> (2 * (i & 3))) & 3) * (Q >> 2);
    for (i = 0; i < C1.length; i++) C1[i] = mod(C1[i], Q);
    for (i = 0; i < C2.length; i++) C2[i] = mod(C2[i], Q);
    return { c: junta([bytes16(C1), bytes16(C2)], false), k: k };
  }
  function tranca(B, mu) { mu = mu || sorteia(LEN); var r = monta(B, mu); return { segredo: H(["ss", r.c, r.k], LEN), pacote: r.c }; }
  function abre(priv, c) {
    var v = u16(c), C1 = v.subarray(0, NB * N), C2 = v.subarray(NB * N), mu = new Uint8Array(LEN), i, j, x;
    for (i = 0; i < NB; i++) for (j = 0; j < NB; j++) {
      var acc = C2[i * NB + j]; for (x = 0; x < N; x++) if (priv.S[x * NB + j]) acc -= C1[i * N + x];
      var m = ((mod(acc, Q) + (Q >> 3)) >> 13) & 3, n = i * NB + j; mu[15 - (n >> 2)] |= m << (2 * (n & 3));
    }
    var r = monta(priv.B, mu), igual = r.c.length === c.length; if (igual) for (i = 0; i < c.length; i++) if (r.c[i] !== c[i]) { igual = false; break; }
    return { segredo: H(["ss", c, igual ? r.k : priv.recusa], LEN), conferiu: igual };
  }

  // ---------- as folhas do Mapa ----------
  var REINO = [1, 2, 4, 5, 7, 8], KL = [0, 1, 3, 4, 6, 7], IDA = 2, VOLTA = 5, V3 = [9, 3, 6], V3i = { 9: 0, 3: 1, 6: 2 };
  function montaFolha(idx) {
    var f = [], n, k, c; for (n = 0; n < 8; n++) f.push([0, 0, 0, 0, 0, 0, 0, 0]);
    for (n = 0; n < 36; n++) f[KL[Math.floor(n / 6)]][KL[n % 6]] = REINO[idx[n]];
    f[IDA][IDA] = f[IDA][VOLTA] = f[VOLTA][IDA] = f[VOLTA][VOLTA] = 9;
    KL.forEach(function (k, a) {
      var gl = 0, pl = 0, gc = 0, pc = 0;
      for (c = 0; c < 6; c++) { var il = idx[6 * a + c], ic = idx[6 * c + a]; gl += il % 2; pl += il >> 1; gc += ic % 2; pc += ic >> 1; }
      f[k][IDA] = gl % 2 ? 6 : 3; f[k][VOLTA] = V3[pl % 3]; f[IDA][k] = gc % 2 ? 6 : 3; f[VOLTA][k] = V3[pc % 3];
    });
    return f;
  }
  function leFolha(f) { var d = []; KL.forEach(function (r) { KL.forEach(function (c) { d.push(REINO.indexOf(f[r][c])); }); }); return d; }
  function escreve(semente) {
    var n = BigInt("0x" + hex(semente)), d = [], i; for (i = 0; i < 100; i++) { d.push(Number(n % 6n)); n /= 6n; }
    while (d.length % 36) d.push(0);
    var fs = []; for (i = 0; i < d.length; i += 36) fs.push(montaFolha(d.slice(i, i + 36))); return fs;
  }
  function leSemente(folhas) {
    var d = []; folhas.forEach(function (f) { d = d.concat(leFolha(f)); });
    var n = 0n; for (var i = d.length - 1; i >= 0; i--) n = n * 6n + BigInt(d[i]);
    if (n >> 256n) return null;
    return deHex(n.toString(16).padStart(64, "0"));
  }
  function linhasDaCasa(r, c) { return [r, 6 + c, 12 + mod(r - c, 6), 18 + (r + c) % 6]; }
  function somas(idx) {
    var s = new Array(48).fill(0);
    for (var n = 0; n < 36; n++) linhasDaCasa(Math.floor(n / 6), n % 6).forEach(function (l) { s[2 * l] += idx[n] % 2; s[2 * l + 1] += idx[n] >> 1; });
    for (var i = 0; i < 48; i++) s[i] %= (i % 2 ? 3 : 2); return s;
  }
  function numero(idx) { var c = 0; for (var i = 0; i < 36; i++) c = (c * 31 + idx[i] + 1) % 216; return c; }
  function extras(f) {
    var idx = leFolha(f), s = somas(idx), c = numero(idx), r = [];
    for (var l = 12; l < 24; l++) r.push(s[2 * l] + 2 * s[2 * l + 1]);
    return r.concat([Math.floor(c / 36), Math.floor(c / 6) % 6, c % 6]);
  }
  function folhasExtras(folhas) {
    var d = []; folhas.forEach(function (f) { d = d.concat(extras(f)); }); while (d.length % 36) d.push(0);
    var fs = []; for (var i = 0; i < d.length; i += 36) fs.push(montaFolha(d.slice(i, i + 36))); return fs;
  }
  var ELEM = [], TAB = {};
  (function () {
    function marca(pares) { var v = new Array(48).fill(0); pares.forEach(function (p) { v[p[0]] = p[1]; }); return v; }
    for (var n = 0; n < 36; n++) for (var dg = 0; dg < 2; dg++) for (var dp = 0; dp < 3; dp++) if (dg || dp) {
      var ps = []; linhasDaCasa(Math.floor(n / 6), n % 6).forEach(function (l) { ps.push([2 * l, dg], [2 * l + 1, dp]); });
      ELEM.push({ tipo: "reino", n: n, dg: dg, dp: dp, m: marca(ps) });
    }
    for (var l = 0; l < 12; l++) {
      ELEM.push({ tipo: "ida", n: l, dg: 1, dp: 0, m: marca([[2 * l, 1]]) });
      for (var d = 1; d < 3; d++) ELEM.push({ tipo: "volta", n: l, dg: 0, dp: d, m: marca([[2 * l + 1, d]]) });
    }
    ELEM.forEach(function (e, k) { TAB[e.m.join("")] = k; });
  })();
  /* confere uma folha da chave com as 15 casas extras dela. devolve {estado, folha, consertos} */
  function confereBase(f, ex) {
    f = f.map(function (l) { return l.slice(); }); var pilar = 0, i, j;
    [IDA, VOLTA].forEach(function (p) { [IDA, VOLTA].forEach(function (q) { if (f[p][q] !== 9) { f[p][q] = 9; pilar++; } }); });
    var idx = leFolha(f); if (idx.indexOf(-1) >= 0) return { estado: "sem conserto", folha: null };
    var guard = new Array(48).fill(0);
    KL.forEach(function (k, j) {
      guard[2 * j] = f[k][IDA] === 6 ? 1 : 0; guard[2 * j + 1] = V3i[f[k][VOLTA]] || 0;
      guard[2 * (6 + j)] = f[IDA][k] === 6 ? 1 : 0; guard[2 * (6 + j) + 1] = V3i[f[VOLTA][k]] || 0;
    });
    for (j = 0; j < 12; j++) { guard[2 * (12 + j)] = ex[j] % 2; guard[2 * (12 + j) + 1] = ex[j] >> 1; }
    var S = somas(idx).map(function (v, i) { return mod(v - guard[i], i % 2 ? 3 : 2); }), chave = S.join(""), achados = [];
    if (!S.some(Boolean)) achados = [[]];
    else if (TAB[chave] !== undefined) achados = [[TAB[chave]]];
    else {
      var vistos = {};
      for (var a = 0; a < ELEM.length; a++) {
        var b = TAB[S.map(function (v, i) { return mod(v - ELEM[a].m[i], i % 2 ? 3 : 2); }).join("")];
        if (b !== undefined && !(ELEM[a].tipo === ELEM[b].tipo && ELEM[a].n === ELEM[b].n)) vistos[Math.min(a, b) + "," + Math.max(a, b)] = [a, b];
      }
      achados = Object.keys(vistos).map(function (k) { return vistos[k]; });
    }
    if (achados.length !== 1) return { estado: "sem conserto", folha: null };
    var g = idx.slice();
    achados[0].forEach(function (k) { var e = ELEM[k]; if (e.tipo === "reino") { var v = g[e.n]; g[e.n] = mod(v % 2 - e.dg, 2) + 2 * mod((v >> 1) - e.dp, 3); } });
    if (numero(g) !== ex[12] * 36 + ex[13] * 6 + ex[14]) return { estado: "sem conserto", folha: null };
    var n = achados[0].length + pilar;
    return { estado: n ? "consertada" : "ok", folha: montaFolha(g), consertos: n };
  }
  /* casa de reino com número impossível (3, 6, 9) é um erro que já se sabe onde está: tenta os 6 valores */
  function confere(f, ex) {
    var ruins = []; KL.forEach(function (r) { KL.forEach(function (c) { if (REINO.indexOf(f[r][c]) < 0) ruins.push([r, c]); }); });
    if (!ruins.length) return confereBase(f, ex);
    if (ruins.length > 2) return { estado: "sem conserto", folha: null };
    var achadas = {}, total = Math.pow(6, ruins.length);
    for (var t = 0; t < total; t++) {
      var g = f.map(function (l) { return l.slice(); }), x = t;
      ruins.forEach(function (p) { g[p[0]][p[1]] = REINO[x % 6]; x = Math.floor(x / 6); });
      var r = confereBase(g, ex);
      if (r.folha && (r.consertos || 0) + ruins.length <= 2) achadas[textoDasFolhas([r.folha])] = { folha: r.folha, n: (r.consertos || 0) + ruins.length };
    }
    var ks = Object.keys(achadas); if (ks.length !== 1) return { estado: "sem conserto", folha: null };
    return { estado: "consertada", folha: achadas[ks[0]].folha, consertos: achadas[ks[0]].n };
  }
  function textoDasFolhas(folhas) { return folhas.map(function (f) { return f.map(function (l) { return l.join(" "); }).join("\n"); }).join("\n\n") + "\n"; }
  function folhasDoTexto(t) {
    var nums = (t.match(/[1-9]/g) || []).map(Number); if (nums.length !== 320) return null;
    var fs = []; for (var k = 0; k < 5; k++) { var f = []; for (var r = 0; r < 8; r++) f.push(nums.slice(64 * k + 8 * r, 64 * k + 8 * r + 8)); fs.push(f); }
    return fs;
  }
  /* 5 folhas (3 da chave + 2 de conferência) -> {semente, estados[], folhas consertadas} ou erro */
  function recupera(cinco) {
    var d = []; for (var k = 3; k < 5; k++) d = d.concat(leFolha(cinco[k]));
    if (d.indexOf(-1) >= 0) return { erro: "As folhas de conferência têm um número que não é de reino (1, 2, 4, 5, 7, 8)." };
    var boas = [], estados = [];
    for (k = 0; k < 3; k++) {
      var r = confere(cinco[k], d.slice(15 * k, 15 * k + 15)); estados.push(r);
      if (!r.folha) return { erro: "A folha " + (k + 1) + " está estragada demais e não tem conserto único.", estados: estados };
      boas.push(r.folha);
    }
    var sem = leSemente(boas); if (!sem) return { erro: "As folhas não formam uma chave válida.", estados: estados };
    return { semente: sem, estados: estados, folhas: boas.concat(folhasExtras(boas)) };
  }
  function cincoFolhas(semente) { var f = escreve(semente); return f.concat(folhasExtras(f)); }

  // ---------- 24 palavras (formato do BIP39, conferência por SHAKE-256) ----------
  function emPalavras(semente, lista) {
    var n = BigInt("0x" + hex(semente) + hex(H(["palavras", semente], 1))), p = [];
    for (var i = 0; i < 24; i++) p.push(lista[Number((n >> BigInt(11 * (23 - i))) & 2047n)]);
    return p.join(" ");
  }
  function dasPalavras(frase, lista) {
    var p = frase.toLowerCase().trim().split(/\s+/), n = 0n; if (p.length !== 24) return { erro: "São necessárias 24 palavras; recebi " + p.length + "." };
    for (var i = 0; i < 24; i++) { var k = lista.indexOf(p[i]); if (k < 0) return { erro: "A palavra \"" + p[i] + "\" não está na lista." }; n = (n << 11n) | BigInt(k); }
    var b = deHex(n.toString(16).padStart(66, "0")), sem = b.subarray(0, 32);
    if (H(["palavras", sem], 1)[0] !== b[32]) return { erro: "As palavras não conferem: alguma está trocada ou fora de ordem." };
    return { semente: sem };
  }

  var api = { shake256: shake256, H: H, hex: hex, deHex: deHex, sorteia: sorteia, MAPA: MAPA, tabela: tabela, daSemente: daSemente, digital: digital, numeroFinal: numeroFinal,
    tranca: tranca, abre: abre, cincoFolhas: cincoFolhas, recupera: recupera, confere: confere, textoDasFolhas: textoDasFolhas, folhasDoTexto: folhasDoTexto,
    emPalavras: emPalavras, dasPalavras: dasPalavras, montaFolha: montaFolha, leFolha: leFolha, N: N, NB: NB, Q: Q };
  if (typeof module !== "undefined") module.exports = api; else raiz.Capsula = api;
})(typeof window !== "undefined" ? window : globalThis);
