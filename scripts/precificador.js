// Precificador pós-reforma tributária (Bonomi Contábil): fórmulas puras, sem tela.
// Usado pela aba "Precificador de produtos e serviços" (inserido na página pelo montar.sh) e pelos testes
// (scripts/precificador.test.mjs). Todas as alíquotas entram em fração (0,104 = 10,4%).
// red = redução de CBS e IBS do produto ou serviço escolhido (0,6 = redução de 60%; 1 = alíquota zero).
const PREC = (() => {
  const LP_SERV = { pis: 0.0065, cofins: 0.03, iss: 0.05, irpj: 0.048, csll: 0.0288 };
  const LP_COM = { pis: 0.0065, cofins: 0.03, irpj: 0.012, csll: 0.0108 };
  const S_SIMPLES = { servico: 0.163, comercio: 0.155 }; // parte média de PIS/Cofins no DAS (faixas 1 a 5 dos Anexos III e I)
  const soma = (l) => l.reduce((s, [, v]) => s + v, 0);
  const cbsIbs = (base, cbs, ibs, red) => ({ cbs: base * cbs * (1 - red), ibs: base * ibs * (1 - red), cbsA: cbs * (1 - red), ibsA: ibs * (1 - red) });

  function resultado(V, atualLinhas, novo) {
    const totAt = soma(atualLinhas);
    const nf = novo.precoBase + novo.cbs + novo.ibs;
    return {
      atual: { linhas: atualLinhas, total: totAt, lucro: V - totAt, preco: V, carga: totAt / V },
      novo: { ...novo, total: soma(novo.linhas), nf },
      variacao: ((nf - V) / V) * 100,
    };
  }

  // Lucro Presumido – Serviços (ISS 5%)
  function lpServico(V, cbs, ibs, red = 0) {
    const t = LP_SERV;
    const pis = V * t.pis, cofins = V * t.cofins, iss = V * t.iss;
    const atual = [["PIS (0,65%)", pis], ["COFINS (3,00%)", cofins], ["ISS (5,00%)", iss], ["IRPJ (4,80%)", V * t.irpj], ["CSLL (2,88%)", V * t.csll]];
    const precoBase = (V - pis - cofins - iss) / (1 - t.iss);
    const issN = precoBase * t.iss, base = precoBase - issN, c = cbsIbs(base, cbs, ibs, red);
    const irpj = precoBase * t.irpj, csll = precoBase * t.csll;
    return resultado(V, atual, {
      precoBase, base, ...c, lucro: precoBase - issN - irpj - csll, imposto: ["ISS (5,00%)", issN],
      linhas: [["CBS*", c.cbs], ["IBS*", c.ibs], ["ISS (5,00%) – ainda vigente em 2027", issN], ["IRPJ (4,80%)", irpj], ["CSLL (2,88%)", csll]],
    });
  }

  // Lucro Presumido – Comércio/Indústria (ICMS informado, I em fração)
  function lpComercio(V, I, cbs, ibs, red = 0) {
    const t = LP_COM, rot = `ICMS (${(I * 100).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%)`;
    const icms = V * I, bPC = V - icms, pis = bPC * t.pis, cofins = bPC * t.cofins;
    const atual = [["PIS (0,65%)", pis], ["COFINS (3,00%)", cofins], [rot, icms], ["IRPJ (1,20%)", V * t.irpj], ["CSLL (1,08%)", V * t.csll]];
    const precoBase = (V - pis - cofins - icms) / (1 - I);
    const icmsN = precoBase * I, base = precoBase - icmsN, c = cbsIbs(base, cbs, ibs, red);
    const irpj = precoBase * t.irpj, csll = precoBase * t.csll;
    return resultado(V, atual, {
      precoBase, base, ...c, lucro: precoBase - icmsN - irpj - csll,
      linhas: [["CBS*", c.cbs], ["IBS*", c.ibs], [rot + " – ainda vigente em 2027", icmsN], ["IRPJ (1,20%)", irpj], ["CSLL (1,08%)", csll]],
    });
  }

  // Simples Nacional (A = alíquota efetiva em fração; tipo "servico" ou "comercio")
  function simples(V, A, tipo, cbs, ibs, red = 0) {
    const S = S_SIMPLES[tipo], redPC = A * S, aN = Math.max(0, A - redPC);
    const precoBase = V * (1 - redPC), dasN = precoBase * aN, c = cbsIbs(precoBase, cbs, ibs, red);
    const pc = (x) => (x * 100).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
    return {
      ...resultado(V, [[`DAS (${pc(A)})`, V * A]], {
        precoBase, base: precoBase, ...c, lucro: precoBase - dasN, aliqDas: aN,
        linhas: [[`DAS (${pc(aN)})`, dasN], ["CBS*", c.cbs], ["IBS*", c.ibs]],
      }),
      participacao: S, reducaoPP: redPC,
    };
  }

  // valores digitados no formato brasileiro ("1.000,00", "18", "5,5%")
  function lerNumero(s) {
    s = String(s ?? "").replace(/[R$\s% ]/g, "");
    if (!s || !/^\d{1,3}(\.\d{3})*(,\d+)?$|^\d+(,\d+)?$|^\d+\.\d+$/.test(s)) return NaN;
    return /,/.test(s) || /^\d{1,3}(\.\d{3})+$/.test(s) ? Number(s.replace(/\./g, "").replace(",", ".")) : Number(s);
  }

  return { lpServico, lpComercio, simples, lerNumero, S_SIMPLES };
})();
if (typeof module !== "undefined") module.exports = PREC;
