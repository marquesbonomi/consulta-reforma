# Chat "Pergunte sobre a reforma" — instalação do servidor intermediário (Cloudflare Workers)

O chat da consulta (aba **Pergunte sobre a reforma**) precisa de um pequeno servidor que guarda a chave
da API da Anthropic, confere o login e limita a 30 perguntas por pessoa por dia. Ele fica no
Cloudflare Workers (plano gratuito), num endereço `*.workers.dev`. **Não mexe no domínio nem no Registro.br.**

## 1. Chave da API da Anthropic só para o chat (uma vez)
A Bonomi já tem conta e crédito na API (usada pelos robôs do Zap Contábil, vigias e Sucesso do Cliente).
**Não criar conta nova**: só uma chave própria para o chat, para o gasto ficar separado e poder ter teto próprio.
1. Entre em **console.anthropic.com** (conta da Bonomi).
2. *Settings* → **Workspaces** → **Create Workspace** → nome: `Consulta Reforma`.
   No workspace, defina o **limite de gasto mensal** (o teto vale só para o chat).
3. *API Keys* → **Create Key** → workspace `Consulta Reforma`, nome: `chat-consulta-reforma` → copie a chave.
   Ela vai direto para o segredo do Worker (passo 4). Não envie por WhatsApp, e-mail ou chat.
4. Se precisar parar o chat, desative só essa chave: os robôs do Zap continuam funcionando.

## 2. Criar o Worker (uma vez)
Na **mesma conta da Cloudflare** em que já roda o `zap-roteador` (não mexer nele):
1. **dash.cloudflare.com** → **Workers & Pages** → **Create** → **Create Worker** → nome: `chat-reforma` → **Deploy**.
   O endereço será `https://chat-reforma.bonomi.workers.dev`.
2. **Edit code**: apague todo o conteúdo do editor, cole o conteúdo de `chat/dist/worker.js` e clique em **Deploy**.

## 3. Contador diário (KV)
1. Menu **Storage & Databases** → **KV** → **Create** → nome: `chat-reforma-limites`.
2. Volte ao Worker `chat-reforma` → **Settings** → **Bindings** → **Add** → **KV namespace**:
   Variable name `LIMITES`, namespace `chat-reforma-limites` → **Save**.

## 4. Segredos e variáveis do Worker
Worker `chat-reforma` → **Settings** → **Variables and Secrets** → **Add**:

| Tipo | Nome | Valor |
|---|---|---|
| Secret | `ANTHROPIC_API_KEY` | a chave da API do passo 1 |
| Secret | `CHAVE_CHAT` | o código enviado pela Bonomi/Claude (gerado por `scripts/proteger.mjs --chave-chat`) |
| Text | `ORIGENS` | `https://crt.bonomi.com.br,https://marquesbonomi.github.io` |
| Text | `LIMITE_DIA` | `30` |

**Deploy** de novo, se o painel pedir.

## 5. Ligar o chat na consulta
Copie o endereço do Worker (algo como `https://chat-reforma.SEU-SUBDOMINIO.workers.dev`) e passe ao Claude:
ele grava em `chat.json` e remonta o site.

## Manutenção
- **Normas novas**: a base de busca (`corpus.bin`) é remontada com o site; o Worker não precisa mudar.
- **Mudou a chave do site** (`acesso.json` recriado): gere a nova `CHAVE_CHAT` e troque o segredo no Worker.
- **Código do Worker** (`chat/worker.mjs`): depois de alterar, rodar `npm run build` e `npm test` em `chat/`,
  e colar de novo `chat/dist/worker.js` no editor da Cloudflare.
- Modelo: Claude Opus 5.5, esforço `medium`, com fallback automático do servidor da Anthropic.
  As perguntas não são guardadas; o KV guarda só um contador por pessoa por dia (resumo do e-mail), que expira em 2 dias.
