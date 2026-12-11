# Consulta Reforma Tributária — regras para o Claude

Página da Bonomi Contábil, protegida por login, para consultar benefícios de IBS/CBS.
Endereço oficial: **https://crt.bonomi.com.br/** — usar só esse (não citar mais o endereço github.io).
Falar em português, direto. Público é cliente: linguagem simples, sem jargão interno.

- Qualquer commit no `main` publica o site (GitHub Pages). Testar antes.
- Norma nova chega como PDF/zip na conversa: seguir "Quando sair norma nova" do README.
  Sempre registrar a norma em `NORMAS` (build.py), mesmo quando não tem efeito.
- Sempre que mexer no acervo (e quando o dono pedir), verificar novidades no site do Comitê Gestor: `node scripts/verificar_cgibs.mjs` (lista só o que ainda não está em `fontes/` nem em `fontes/cgibs-vistos.txt`). Analisar cada item; o que ficar de fora (manual técnico, edital, assunto interno) vai para `cgibs-vistos.txt` com o motivo. Atos da Receita com o CGIBS também saem em normas.receita.fazenda.gov.br (texto em normasinternet2…/#/consulta/externa/imprimir/ID/visao/multivigente).
- Nunca inventar item, código ou percentual: tudo tem que sair do texto da norma, com o artigo citado.
- Alíquotas padrão da tela (em `scripts/template.html`): CBS 10,4% e IBS 0,1% (referência de 10,5% fixada pelo Senado para 2027, menos 0,1 p.p. do IBS). Ao mudar, trocar também a chave `rt27-` do navegador e o texto `aliqTxt` do chat.
- Nada de dado de cliente, senha ou token neste repositório.
- CNAE e regras por atividade da NBS são ligações por afinidade (`CNAE_MAP`/`NBS_MAP` no build.py), não tabela oficial: a tela avisa isso. Ao mudar, citar o artigo que justifica.
- O site é protegido por login: `montar.sh` precisa de EMAIL_ACESSO e SENHA_ACESSO (pedir ao dono; nunca gravar em arquivo). Nunca publicar `dados/aberto.html` nem commitar `dados/`.
- Chat: `chat/worker.mjs` (Cloudflare Worker, colado à mão pelo dono) e `chat.json` (endereço). Norma nova só exige remontar o site (corpus.bin vai junto). Nunca pedir nem gravar a chave da API da Anthropic.
