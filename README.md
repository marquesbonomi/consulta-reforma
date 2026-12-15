# Consulta Reforma Tributária — Bonomi Contábil

Página de consulta, **protegida por login**, (repositório `marquesbonomi/consulta-reforma`) dos benefícios de IBS e CBS por NCM, NBS ou atividade.

No ar em: **https://crt.bonomi.com.br/** (endereço oficial, definido pela Bonomi; o GitHub Pages publica sozinho a cada mudança no `main`). Usar só esse endereço em comunicações e atualizações.

## Base legal usada
- LC 214/2025, texto atualizado com a LC 227/2026 (`fontes/lc-214-2025-atualizada.pdf`): anexos com NCM/NBS.
- Resolução CGIBS nº 6/2026, regulamento do IBS (`fontes/resolucao-cgibs-6-2026-regulamento-ibs.pdf`).
- Regulamento da CBS (`fontes/decreto-12955-2026-regulamento-cbs.pdf`, texto consolidado do Planalto, já com o Decreto nº 13.194/2026): mesma numeração de artigos do regulamento do IBS; `cbs_arts.py` separa os artigos (descarta a redação antiga riscada) e `cbs_anexos.py` lê as listas dos Anexos III, IV e V (benefícios condicionados).
- Tabela NCM vigente (`fontes/tabela-ncm-vigente.xlsx`, Siscomex/Gecex): códigos e descrições oficiais.
- TIPI (`fontes/tipi.pdf`): alíquota de IPI por NCM, mostrada como informação.
- NBS 2.0 (`fontes/nbs-2.0.pdf`): códigos e descrições dos serviços.
- CNAE-Subclasses 2.3 (`fontes/cnae-subclasses-2.3.xlsx`, IBGE): atividades econômicas.
- Demais resoluções do CGIBS analisadas em `fontes/resolucoes/` (a lista e o efeito de cada uma estão em `NORMAS`, no fim de `scripts/build.py`, e na aba "Normas consideradas" da página).
- Cartilhas oficiais da Receita Federal em `fontes/cartilhas/` (cashback; medicamentos e saúde menstrual; locação de imóveis): entram no chat página por página (lista `CARTILHAS` em `scripts/corpus.py`) e geram avisos de "Atualização" nas fichas (`CARTILHA` em `scripts/build.py`). Cartilha nova: copiar o PDF para lá e incluir o nome nas duas listas e em `NORMAS`.
- Legislação de base em `fontes/legislacao/` e atos conjuntos RFB/CGIBS em `fontes/atos/` (EC 132/2023, LC 227/2026, Portaria Conjunta MF/CGIBS 7/2026, Portarias RFB 501/2024 e 549/2025, conforme a página "Principais marcos regulatórios" da Receita): entram no chat artigo por artigo (`scripts/legislacao.py`). O art. 174 da LC 227, que reescreve a LC 214, entra só resumido, porque a LC 214 já está atualizada.

## Como a página é montada
`scripts/montar.sh` lê os PDFs de `fontes/` e gera `dados/data.json` e `index.html`:
1. `tables.py` extrai as tabelas dos anexos da LC 214 (páginas 260 a 283 do PDF atual).
2. `arts.py` separa o regulamento em artigos (para mostrar o texto de cada benefício).
3. `tipi.py` lê a TIPI e `ncm.py` junta a Tabela NCM com o IPI (`dados/ncm.json`). NCM fora das listas de benefício = alíquota cheia.
4. `nbs.py` lê a NBS e `cnae.py` lê a CNAE. A lei não liga benefícios a CNAE, e a redução de 30% e os regimes específicos não têm lista de NBS: as ligações "regras que podem se aplicar" ficam em `CNAE_MAP` e `NBS_MAP` no `build.py` (um `!` na frente exclui uma regra, ex.: alimentação sob contrato, art. 397).
5. `build.py` junta tudo: anexos (tratamento, redução, artigos), atividades e regimes, lista de normas.
6. O resultado é embutido em `scripts/template.html` (a tela, com o logotipo) e vira o `index.html`.

## Quando sair norma nova
1. Tabela NCM ou TIPI nova: substituir `fontes/tabela-ncm-vigente.xlsx` ou `fontes/tipi.pdf` (mesmo nome) e conferir o texto de vigência no topo da página.
   Norma nova: colocar o PDF em `fontes/resolucoes/` (ou substituir a LC/regulamento em `fontes/` se for texto consolidado novo).
2. Ler a norma e decidir o efeito: muda lista de NCM/NBS, redução, alíquota, data de início, ou nada.
3. Ajustar `scripts/build.py` (entradas `add(...)`, `ANEXOS`, `NORMAS`) e, se a LC mudar de paginação, o intervalo de páginas em `scripts/tables.py`.
4. Rodar `scripts/montar.sh`, abrir o `index.html` e testar alguns códigos.
5. Commit no `main` = publicar.

## Acesso (login)
- O `index.html` publicado é só a tela de login (`scripts/login.html`) com o conteúdo da consulta criptografado
  (AES-256-GCM). A chave do conteúdo fica em `acesso.json`, cifrada uma vez para cada acesso com uma chave
  derivada de e-mail + senha (PBKDF2-SHA256, 600 mil iterações). **E-mail e senha não ficam no repositório.**
- Montar o site exige o e-mail e a senha de um acesso já cadastrado:
  `EMAIL_ACESSO=... SENHA_ACESSO=... bash scripts/montar.sh`. Sem eles, o `index.html` não é atualizado.
- Incluir um acesso: `EMAIL_ACESSO=... SENHA_ACESSO=... node scripts/proteger.mjs --incluir NOVO_EMAIL NOVA_SENHA acesso.json`
  e depois rodar o `montar.sh`. Para tirar um acesso, apagar a entrada dele em `acesso.json` não basta (quem já
  tinha a chave continua abrindo): é preciso recriar a chave (apagar `acesso.json`, recadastrar quem fica) e remontar.
- A base montada (`dados/`) e a versão aberta (`dados/aberto.html`) ficam fora do git.

## Chat "Pergunte sobre a reforma"
- Aba dentro da consulta. A busca dos trechos é feita na página: `scripts/corpus.py` monta `dados/corpus.json`
  (LC 214 e regulamentos artigo por artigo, itens de anexos, atividades e textos das abas) e o `montar.sh`
  publica criptografado como `corpus.bin`.
- O servidor intermediário (`chat/worker.mjs`, Cloudflare Workers) guarda a chave da API, confere a `CHAVE_CHAT`,
  limita 30 perguntas por pessoa por dia e chama o Claude Opus 5.5. Instalação: `chat/COMO-INSTALAR.md`.
- Endereço do Worker em `chat.json` (`{"url": "..."}`); vazio = aba mostra "chat em configuração".
- Testes do Worker: `cd chat && npm install && npm run build && npm test` (API simulada, sem custo).

## Verificar novidades no site do Comitê Gestor

`node scripts/verificar_cgibs.mjs` abre as seções de cgibs.gov.br (resoluções, atos conjuntos, atos técnicos, portarias, cartilhas, guias, comunicados, documentos técnicos e notícias) e lista o que ainda não está no acervo. O que for analisado e deixado de fora entra em `fontes/cgibs-vistos.txt`, com o motivo. `--todos` lista tudo.

## Precificador de produtos e serviços

Aba da consulta. As fórmulas ficam em `scripts/precificador.js` (inserido na página pelo `montar.sh`) e são conferidas por `node --test scripts/precificador.test.mjs` (referências do prompt original: LP Serviço base 913,50; LP Comércio com ICMS 18% base 790,07; Simples Serviço 6% preço base 990,22; Simples Comércio 4% preço base 993,80). A busca de produto (NCM) ou serviço (NBS e atividades) usa as mesmas regras da primeira tela e aplica a redução do item escolhido à CBS e ao IBS.

## Planilha de NCMs no chat

Na aba "Pergunte sobre a reforma", o botão "Anexar planilha" lê um .xlsx ou .csv do cliente **no próprio navegador** (nada vai para servidor nem para a IA), acha a coluna de NCM, aplica as mesmas regras da consulta a cada código e devolve a planilha com colunas de tratamento, redução, CBS, IBS, Imposto Seletivo, base legal e observação. Leitura e gravação de planilhas: `scripts/planilha.js` (sem bibliotecas externas), inserido pelo `montar.sh`; testes em `node --test scripts/planilha.test.mjs`.
