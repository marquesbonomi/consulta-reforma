// Verifica se o site do Comitê Gestor (https://cgibs.gov.br) publicou algo novo.
// Abre cada seção no navegador (parte do site só aparece com JavaScript), junta os arquivos publicados
// (/upload/arquivos/...) e as notícias, e mostra só o que ainda não está no acervo.
// "Conhecido" = nome do arquivo já existe em fontes/, ou está em fontes/cgibs-vistos.txt (arquivos guardados com
// outro nome, ou analisados e deixados de fora de propósito, e notícias já lidas).
// Uso: node scripts/verificar_cgibs.mjs        (precisa do Playwright e de acesso a cgibs.gov.br)
import { chromium } from "/opt/node22/lib/node_modules/playwright/index.mjs";
import fs from "node:fs"; import path from "node:path";
const RAIZ = path.join(path.dirname(new URL(import.meta.url).pathname), "..");
const SECOES = ["inicial", "resolucoes", "regulamentos", "atos-conjuntos", "atos-tecnicos-conjuntos", "portarias", "portarias-conjuntas",
  "portarias-direx", "legislacoes", "leis", "relatorios", "noticias-menu", "cartilhas", "guias", "comunicados-oficiais", "documentos-tecnicos"];
const LISTAS = new Set(["cartilhas", "guias", "comunicados-oficiais", "documentos-tecnicos"]); // entra em cada item para achar o arquivo
const MENU = /^\/(inicial|institucional|quem-somos|conselho-superior|organograma|regimento-interno|restrito|imprensa|noticias-menu|central-de-conteudo|guias|cartilhas|comunicados-oficiais|documentos-tecnicos|videos|editais-de-chamamento-publico|editais-de-credenciamento|legislacoes|leis|resolucoes|regulamentos|portarias|atos-conjuntos|relatorios|atos-tecnicos-conjuntos|portarias-direx|portarias-conjuntas|transparencia|portal-de-servicos|contratacoes|plano-de-contratacoes-anual|acessibilidade|aviso-de-cookies|termos-de-uso|mapa-do-site|fale-conosco|ouvidoria)$/;
const conhecidos = new Set();
(function varre(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) e.isDirectory() ? varre(path.join(d, e.name)) : conhecidos.add(e.name.toLowerCase()); })(path.join(RAIZ, "fontes"));
const vistos = path.join(RAIZ, "fontes", "cgibs-vistos.txt");
if (fs.existsSync(vistos)) for (const l of fs.readFileSync(vistos, "utf8").split("\n")) { const k = l.split("|")[0].trim().toLowerCase(); if (k && !k.startsWith("#")) { conhecidos.add(k); if (!k.includes("/") && !k.includes(".")) conhecidos.add("noticia/" + k); } }  // aceita notícia anotada sem o prefixo "noticia/"
const px = process.env.HTTPS_PROXY || process.env.https_proxy;
const b = await chromium.launch({ ...(px ? { proxy: { server: px } } : {}), args: ["--ignore-certificate-errors"] });
const p = await b.newPage(); const achados = new Map();
async function links(url) {
  await p.goto(url, { waitUntil: "domcontentloaded", timeout: 90000 }); await p.waitForTimeout(2500);
  return p.$$eval("a", (as) => as.map((a) => [a.getAttribute("href") || "", a.innerText.trim().replace(/\s+/g, " ")]));
}
for (const s of SECOES) {
  let ls; try { ls = await links(`https://cgibs.gov.br/${s}`); } catch (e) { console.log(`[erro] ${s}: ${e.message}`); continue; }
  const itens = [];
  for (const [h, t] of ls) {
    if (/\/upload\/arquivos\//.test(h)) { const n = path.basename(h).toLowerCase(); if (!achados.has(n)) achados.set(n, [s, t, h.startsWith("http") ? h : "https://cgibs.gov.br" + h]); }
    else if (h.startsWith("/") && !h.startsWith("/upload") && !MENU.test(h) && h.split("-").length >= 3 && !h.includes("?")) {
      if (LISTAS.has(s)) itens.push([h, t]);
      else if (s === "inicial" || s === "noticias-menu") { const k = "noticia" + h; if (!achados.has(k) && t) achados.set(k, [s, t, "https://cgibs.gov.br" + h]); }
    }
  }
  for (const [h, t] of [...new Map(itens).entries()]) {
    try { for (const [h2, t2] of await links("https://cgibs.gov.br" + h)) if (/\/upload\/arquivos\//.test(h2)) { const n = path.basename(h2).toLowerCase(); if (!achados.has(n)) achados.set(n, [s, `${t} › ${t2}`, h2.startsWith("http") ? h2 : "https://cgibs.gov.br" + h2]); } }
    catch (e) { console.log(`[erro] ${h}: ${e.message}`); }
  }
}
await b.close();
const todos = process.argv.includes("--todos");
const novos = [...achados.entries()].filter(([k]) => todos || !conhecidos.has(k));
for (const [k, [s, t, u]] of novos.sort((a, b) => a[1][0].localeCompare(b[1][0]))) console.log(`${s} | ${t.slice(0, 110)} | ${u}`);
console.log(`\n${novos.length} ${todos ? "itens" : "novos"} de ${achados.size} encontrados`);
