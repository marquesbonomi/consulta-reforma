// Gera o index.html protegido: tela de login + conteúdo da consulta criptografado (AES-256-GCM).
// A chave do conteúdo (K) fica guardada só de forma cifrada, uma vez para cada acesso, com uma chave
// derivada de e-mail + senha (PBKDF2-SHA256). Nem o e-mail nem a senha ficam no repositório.
//
// Uso:
//   EMAIL_ACESSO=... SENHA_ACESSO=... node scripts/proteger.mjs aberto.html index.html acesso.json
//     → criptografa aberto.html; o e-mail/senha informados precisam ser de um acesso já cadastrado
//       (no primeiro uso, sem acesso.json, cria a chave e cadastra esse acesso).
//   ... node scripts/proteger.mjs --incluir NOVO_EMAIL NOVA_SENHA acesso.json
//   ... node scripts/proteger.mjs --corpus dados/corpus.json corpus.bin acesso.json
//     → base de busca do chat, compactada (gzip) e criptografada com a mesma chave do site
//   ... node scripts/proteger.mjs --chave-chat acesso.json
//     → mostra a CHAVE_CHAT a colar como segredo no Worker da Cloudflare (derivada da chave do site)
//     → cadastra mais um acesso (EMAIL_ACESSO/SENHA_ACESSO de um acesso existente liberam a chave).
import { webcrypto as wc } from 'node:crypto';
import fs from 'node:fs';
import zlib from 'node:zlib';
const ITER = 600000;
const b64 = (u) => Buffer.from(u).toString('base64');
const ub64 = (s) => new Uint8Array(Buffer.from(s, 'base64'));
const enc = new TextEncoder();
const norm = (email) => String(email).trim().toLowerCase();

async function chaveDe(email, senha, salt) {
  const base = await wc.subtle.importKey('raw', enc.encode(norm(email) + '\n' + senha), 'PBKDF2', false, ['deriveKey']);
  return wc.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ITER }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
async function embrulha(K, email, senha) {
  const salt = wc.getRandomValues(new Uint8Array(16)), iv = wc.getRandomValues(new Uint8Array(12));
  const ck = await chaveDe(email, senha, salt);
  return { salt: b64(salt), iv: b64(iv), k: b64(new Uint8Array(await wc.subtle.encrypt({ name: 'AES-GCM', iv }, ck, K))) };
}
async function abre(acesso, email, senha) {
  for (const u of acesso.users) {
    try {
      const ck = await chaveDe(email, senha, ub64(u.salt));
      return new Uint8Array(await wc.subtle.decrypt({ name: 'AES-GCM', iv: ub64(u.iv) }, ck, ub64(u.k)));
    } catch { /* não é este acesso */ }
  }
  return null;
}
function exige(v, nome) { if (!v) { console.error(`Falta ${nome}.`); process.exit(1); } return v; }

const args = process.argv.slice(2);
const EMAIL = process.env.EMAIL_ACESSO, SENHA = process.env.SENHA_ACESSO;

async function chaveDoSite(arq) {
  const acesso = JSON.parse(fs.readFileSync(exige(arq, 'acesso.json')));
  const K = await abre(acesso, exige(EMAIL, 'EMAIL_ACESSO'), exige(SENHA, 'SENHA_ACESSO'));
  if (!K) { console.error('E-mail/senha de acesso não conferem.'); process.exit(1); }
  return K;
}
// chave do chat = HMAC-SHA256(chave do site, "chat-v1"); a página calcula a mesma coisa depois do login
async function chaveChat(K) {
  const hk = await wc.subtle.importKey('raw', K, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return Buffer.from(await wc.subtle.sign('HMAC', hk, enc.encode('chat-v1'))).toString('hex');
}
if (args[0] === '--chave-chat') {
  console.log(await chaveChat(await chaveDoSite(args[1])));
  process.exit(0);
}
if (args[0] === '--corpus') {
  const [, entrada, saida, arq] = args;
  const K = await chaveDoSite(arq);
  const ck = await wc.subtle.importKey('raw', K, 'AES-GCM', false, ['encrypt']);
  const iv = wc.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await wc.subtle.encrypt({ name: 'AES-GCM', iv }, ck, zlib.gzipSync(fs.readFileSync(exige(entrada, 'corpus.json')), { level: 9 })));
  fs.writeFileSync(exige(saida, 'saída'), Buffer.concat([Buffer.from(iv), Buffer.from(ct)]));
  console.log('Base do chat criptografada:', saida, `(${(fs.statSync(saida).size / 1e6).toFixed(2)} MB)`);
  process.exit(0);
}

if (args[0] === '--incluir') {
  const [, novoEmail, novaSenha, arq] = args;
  const acesso = JSON.parse(fs.readFileSync(exige(arq, 'acesso.json')));
  const K = await abre(acesso, exige(EMAIL, 'EMAIL_ACESSO'), exige(SENHA, 'SENHA_ACESSO'));
  if (!K) { console.error('E-mail/senha de acesso não conferem.'); process.exit(1); }
  acesso.users.push(await embrulha(K, exige(novoEmail, 'novo e-mail'), exige(novaSenha, 'nova senha')));
  fs.writeFileSync(arq, JSON.stringify(acesso, null, 1));
  console.log('Acesso incluído. Total de acessos:', acesso.users.length);
  process.exit(0);
}

const [entrada, saida, arqAcesso, arqLogin] = args;
exige(entrada, 'arquivo aberto'); exige(saida, 'arquivo de saída'); exige(arqAcesso, 'acesso.json');
let acesso, K;
if (fs.existsSync(arqAcesso)) {
  acesso = JSON.parse(fs.readFileSync(arqAcesso));
  K = await abre(acesso, exige(EMAIL, 'EMAIL_ACESSO'), exige(SENHA, 'SENHA_ACESSO'));
  if (!K) { console.error('E-mail/senha de acesso não conferem: o site NÃO foi gerado.'); process.exit(1); }
} else {
  K = wc.getRandomValues(new Uint8Array(32));
  acesso = { v: 1, iter: ITER, users: [await embrulha(K, exige(EMAIL, 'EMAIL_ACESSO'), exige(SENHA, 'SENHA_ACESSO'))] };
  fs.writeFileSync(arqAcesso, JSON.stringify(acesso, null, 1));
  console.log('Chave criada e primeiro acesso cadastrado.');
}
const ck = await wc.subtle.importKey('raw', K, 'AES-GCM', false, ['encrypt']);
const iv = wc.getRandomValues(new Uint8Array(12));
const ct = new Uint8Array(await wc.subtle.encrypt({ name: 'AES-GCM', iv }, ck, enc.encode(fs.readFileSync(entrada, 'utf8'))));
const pacote = JSON.stringify({ iter: acesso.iter, users: acesso.users, iv: b64(iv), ct: b64(ct) });
const tela = fs.readFileSync(arqLogin || new URL('./login.html', import.meta.url), 'utf8');
fs.writeFileSync(saida, tela.replace('__PACOTE__', pacote.replace(/</g, '\\u003c')));
console.log('Site protegido gerado:', saida, `(${(fs.statSync(saida).size / 1e6).toFixed(1)} MB, ${acesso.users.length} acesso(s))`);
