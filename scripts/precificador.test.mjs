// Testes do precificador: node --test scripts/precificador.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const P = createRequire(import.meta.url)("./precificador.js");
const perto = (a, b, tol = 0.005) => assert.ok(Math.abs(a - b) <= tol, `${a} ≠ ${b}`);
const CBS = 0.104, IBS = 0.001;

test("Lucro Presumido Serviço: base de CBS/IBS = 913,50", () => {
  const r = P.lpServico(1000, CBS, IBS);
  perto(r.novo.base, 913.5);
  perto(r.novo.cbs, 913.5 * CBS); perto(r.novo.ibs, 913.5 * IBS);
  perto(r.novo.nf, r.novo.precoBase + r.novo.cbs + r.novo.ibs);
  perto(r.novo.precoBase, 961.5789);
  perto(r.atual.total, 6.5 + 30 + 50 + 48 + 28.8);
});

test("Lucro Presumido Comércio (ICMS 18%): base de CBS/IBS = 790,07", () => {
  const r = P.lpComercio(1000, 0.18, CBS, IBS);
  perto(r.novo.base, 790.07);
  perto(r.novo.cbs, r.novo.base * CBS); perto(r.novo.ibs, r.novo.base * IBS);
  perto(r.novo.nf, r.novo.precoBase + r.novo.cbs + r.novo.ibs);
  perto(r.atual.linhas[2][1], 180);
});

test("Simples Serviço (6%): preço base = 990,22", () => {
  const r = P.simples(1000, 0.06, "servico", CBS, IBS);
  perto(r.novo.precoBase, 990.22);
  perto(r.novo.cbs, r.novo.precoBase * CBS); perto(r.novo.ibs, r.novo.precoBase * IBS);
  perto(r.novo.nf, r.novo.precoBase + r.novo.cbs + r.novo.ibs);
  perto(r.atual.total, 60);
});

test("Simples Comércio (4%): preço base = 993,80", () => {
  const r = P.simples(1000, 0.04, "comercio", CBS, IBS);
  perto(r.novo.precoBase, 993.8);
  perto(r.novo.cbs, r.novo.precoBase * CBS); perto(r.novo.ibs, r.novo.precoBase * IBS);
  perto(r.novo.nf, r.novo.precoBase + r.novo.cbs + r.novo.ibs);
});

test("Redução do produto: 60% e alíquota zero", () => {
  const r60 = P.lpComercio(1000, 0.18, CBS, IBS, 0.6);
  perto(r60.novo.cbs, 790.07 * CBS * 0.4); perto(r60.novo.ibs, 790.07 * IBS * 0.4);
  const r0 = P.lpServico(1000, CBS, IBS, 1);
  assert.equal(r0.novo.cbs, 0); assert.equal(r0.novo.ibs, 0);
  perto(r0.novo.nf, r0.novo.precoBase);
});

test("Leitura de números no formato brasileiro", () => {
  assert.equal(P.lerNumero("1.000,00"), 1000);
  assert.equal(P.lerNumero("18"), 18);
  assert.equal(P.lerNumero("5,5%"), 5.5);
  assert.equal(P.lerNumero("R$ 2.500"), 2500);
  assert.ok(Number.isNaN(P.lerNumero("")));
  assert.ok(Number.isNaN(P.lerNumero("abc")));
});
