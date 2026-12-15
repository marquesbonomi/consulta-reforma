// Testes do leitor/gravador de planilhas: node --test scripts/planilha.test.mjs [arquivo.xlsx de exemplo]
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
const P = createRequire(import.meta.url)("./planilha.js");

test("gravar e ler de volta um .xlsx", async () => {
  const blob = P.gravarXlsx([["NCM", "Descrição", "CBS"], ["0402.21.10", "Leite & <cia>", { pct: 0.104 }], ["8703.23.10", "Carro", 1000]], { aba: "Resultado" });
  const linhas = await P.lerXlsx(new Uint8Array(await blob.arrayBuffer()));
  assert.deepEqual(linhas[0], ["NCM", "Descrição", "CBS"]);
  assert.equal(linhas[1][1], "Leite & <cia>");
  assert.equal(+linhas[1][2], 0.104);
  assert.equal(+linhas[2][2], 1000);
});

test("CSV com ponto e vírgula e aspas", () => {
  const l = P.lerCsv('NCM;Produto\n04022110;"Leite; integral"\r\n22021000;Refri\n');
  assert.deepEqual(l[1], ["04022110", "Leite; integral"]);
  assert.equal(l.length, 3);
});

test("NCM: zero à esquerda perdido no Excel e coluna achada pelo cabeçalho", () => {
  assert.equal(P.digNcm(4022110), "04022110");
  assert.equal(P.digNcm("2202.10.00"), "22021000");
  assert.deepEqual(P.acharColunaNcm([["x"], [], ["Código", "Descrição", "NCM"], ["A", "B", "04022110"]]), { cab: 2, col: 2 });
  assert.deepEqual(P.acharColunaNcm([["04022110", "a"], ["22021000", "b"]]), { cab: -1, col: 0 });
});

const exemplo = process.env.PLANILHA_EXEMPLO;
test("ler .xlsx feito no Excel/openpyxl (textos compartilhados e número)", { skip: !exemplo }, async () => {
  const l = await P.lerArquivo("entrada.xlsx", fs.readFileSync(exemplo));
  const c = P.acharColunaNcm(l);
  assert.deepEqual(c, { cab: 2, col: 2 });
  assert.equal(P.digNcm(l[3][2]), "04022110");
  assert.equal(l[7][1], "Remédio & cia <x>");
});
