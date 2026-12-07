// Testa o worker com uma API da Anthropic simulada (nenhuma chamada real, nenhum custo).
import { test } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import worker from "./dist/worker.js";

function apiFalsa(resposta, stop = "end_turn", status = 200) {
  const recebidos = [];
  const srv = http.createServer((req, res) => {
    let corpo = ""; req.on("data", (d) => (corpo += d));
    req.on("end", () => {
      recebidos.push({ url: req.url, headers: req.headers, body: JSON.parse(corpo) });
      if (status !== 200) { res.writeHead(status, { "content-type": "application/json" }); return res.end(JSON.stringify({ type: "error", error: { type: "authentication_error", message: "x" } })); }
      res.writeHead(200, { "content-type": "text/event-stream" });
      const ev = (t, d) => res.write(`event: ${t}\ndata: ${JSON.stringify({ type: t, ...d })}\n\n`);
      ev("message_start", { message: { id: "msg_1", type: "message", role: "assistant", model: "claude-opus-5-5", content: [], stop_reason: null, usage: { input_tokens: 10, output_tokens: 0 } } });
      ev("content_block_start", { index: 0, content_block: { type: "text", text: "" } });
      for (const p of resposta) ev("content_block_delta", { index: 0, delta: { type: "text_delta", text: p } });
      ev("content_block_stop", { index: 0 });
      ev("message_delta", { delta: { stop_reason: stop }, usage: { output_tokens: 5 } });
      ev("message_stop", {});
      res.end();
    });
  });
  return new Promise((ok) => srv.listen(0, () => ok({ srv, url: `http://127.0.0.1:${srv.address().port}`, recebidos })));
}
const kv = () => { const m = new Map(); return { get: async (k) => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); }, m }; };
const U = "a".repeat(64), CH = "c".repeat(64);
const pedido = (body, auth = CH) => new Request("https://chat.test/", { method: "POST", headers: { Origin: "https://crt.bonomi.com.br", Authorization: `Bearer ${auth}`, "Content-Type": "application/json" }, body: JSON.stringify(body) });
const ctx = { waitUntil: () => {} };
async function ler(resp) { const t = await resp.text(); return t.trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)); }
const corpo = { pergunta: "Posso usar o crédito do estoque antes de julho?", usuario: U, trechos: [{ ref: "LC 214/2025, art. 381", t: "Art. 381 ..." }], historico: [] };

test("responde em partes, com CORS, modelo, fallback e trechos na mensagem", async () => {
  const { srv, url, recebidos } = await apiFalsa(["Sim, ", "a partir do mês seguinte [LC 214/2025, art. 381]."]);
  const env = { ANTHROPIC_API_KEY: "sk-teste", ANTHROPIC_BASE_URL: url, CHAVE_CHAT: CH, ORIGENS: "https://crt.bonomi.com.br,https://marquesbonomi.github.io", LIMITES: kv() };
  const r = await worker.fetch(pedido(corpo), env, ctx);
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("Access-Control-Allow-Origin"), "https://crt.bonomi.com.br");
  const linhas = await ler(r);
  assert.equal(linhas.filter((l) => l.t).map((l) => l.t).join(""), "Sim, a partir do mês seguinte [LC 214/2025, art. 381].");
  assert.deepEqual(linhas.at(-1), { fim: true, restantes: 29 });
  const b = recebidos[0].body;
  assert.equal(b.model, "claude-opus-5-5"); assert.equal(b.fallbacks, "default"); assert.equal(b.output_config.effort, "medium");
  assert.match(recebidos[0].headers["anthropic-beta"], /server-side-fallback-2026-07-01/);
  assert.match(b.messages.at(-1).content, /<trecho ref="LC 214\/2025, art. 381">/);
  assert.equal(b.thinking, undefined); assert.equal(b.temperature, undefined);
  srv.close();
});

test("recusa sem a chave do chat e com pedido inválido", async () => {
  const env = { CHAVE_CHAT: CH, ORIGENS: "https://crt.bonomi.com.br", LIMITES: kv() };
  assert.equal((await worker.fetch(pedido(corpo, "errada"), env, ctx)).status, 401);
  assert.equal((await worker.fetch(pedido({ ...corpo, usuario: "x" }), env, ctx)).status, 400);
  assert.equal((await worker.fetch(pedido({ ...corpo, pergunta: "x".repeat(2001) }), env, ctx)).status, 400);
});

test("limite de 30 por dia e por pessoa", async () => {
  const { srv, url } = await apiFalsa(["ok"]);
  const K = kv(); const env = { ANTHROPIC_API_KEY: "k", ANTHROPIC_BASE_URL: url, CHAVE_CHAT: CH, ORIGENS: "https://crt.bonomi.com.br", LIMITES: K };
  for (let i = 0; i < 30; i++) { const r = await worker.fetch(pedido(corpo), env, ctx); assert.equal(r.status, 200); await ler(r); }
  const r = await worker.fetch(pedido(corpo), env, ctx);
  assert.equal(r.status, 429); assert.match((await r.json()).erro, /30 perguntas de hoje/);
  const outro = await worker.fetch(pedido({ ...corpo, usuario: "b".repeat(64) }), env, ctx);
  assert.equal(outro.status, 200); await ler(outro);
  srv.close();
});

test("erro da API: mensagem clara e a pergunta não é descontada", async () => {
  const { srv, url } = await apiFalsa([], "end_turn", 401);
  const K = kv(); const env = { ANTHROPIC_API_KEY: "k", ANTHROPIC_BASE_URL: url, CHAVE_CHAT: CH, ORIGENS: "https://crt.bonomi.com.br", LIMITES: K };
  const linhas = await ler(await worker.fetch(pedido(corpo), env, ctx));
  assert.match(linhas.at(-1).erro, /chave da API/);
  assert.equal([...K.m.values()][0], "0");
  srv.close();
});

test("recusa do modelo vira aviso", async () => {
  const { srv, url } = await apiFalsa([], "refusal");
  const env = { ANTHROPIC_API_KEY: "k", ANTHROPIC_BASE_URL: url, CHAVE_CHAT: CH, ORIGENS: "https://crt.bonomi.com.br", LIMITES: kv() };
  const linhas = await ler(await worker.fetch(pedido(corpo), env, ctx));
  assert.ok(linhas.some((l) => l.aviso && /Não foi possível responder/.test(l.aviso)));
  srv.close();
});
