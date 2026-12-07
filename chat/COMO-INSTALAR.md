# Chat "Pergunte sobre a reforma" — instalação do servidor intermediário (Cloudflare Workers)

O chat da consulta (aba **Pergunte sobre a reforma**) precisa de um pequeno servidor que guarda a chave
da API da Anthropic, confere o login e limita a 30 perguntas por pessoa por dia. Ele fica no
Cloudflare Workers (plano gratuito), num endereço `*.workers.dev`. **Não mexe no domínio nem no Registro.br.**

## 1. Conta da API da Anthropic (uma vez)
1. Entre em **console.anthropic.com** com o e-mail da Bonomi.
2. *Billing*: coloque crédito pré-pago (sugestão inicial: US$ 20).
3. *Limits*: defina um teto mensal de gasto.
4. *API Keys* → **Create Key** → copie a chave (começa com `sk-ant-`). Não envie a chave por chat ou e-mail.

## 2. Criar o Worker (uma vez)
1. Entre em **dash.cloudflare.com** (conta gratuita, com o e-mail da Bonomi).
2. Menu **Workers & Pages** → **Create** → **Create Worker** → nome: `chat-reforma` → **Deploy**.
3. **Edit code**: apague todo o conteúdo do editor, cole o conteúdo de `chat/dist/worker.js` e clique em **Deploy**.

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
