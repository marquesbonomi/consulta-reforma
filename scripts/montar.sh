#!/usr/bin/env bash
# Remonta a base (dados/data.json) a partir dos PDFs em fontes/ e gera o index.html protegido por login.
# Precisa de: pdftotext (poppler-utils), python3 e pdfplumber (pip install pdfplumber).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dados
cd dados
pdftotext -layout ../fontes/resolucao-cgibs-6-2026-regulamento-ibs.pdf reg.txt
python3 -I ../scripts/arts.py reg.txt reg_arts.json
python3 -I ../scripts/alteracoes_ibs.py reg_arts.json ../fontes/resolucoes/resolucao-cgibs-23-2026-altera-regulamento-ibs.pdf
pdftotext -layout ../fontes/lc-214-2025-atualizada.pdf lc.txt
python3 -I ../scripts/simples.py lc.txt simples.json
python3 -I ../scripts/tables.py ../fontes/lc-214-2025-atualizada.pdf
pdftotext -layout ../fontes/tipi.pdf tipi.txt
python3 -I ../scripts/tipi.py tipi.txt tipi.json
python3 -I ../scripts/ncm.py ../fontes/tabela-ncm-vigente.xlsx tipi.json ncm.json
pdftotext -layout ../fontes/nbs-2.0.pdf nbs.txt
python3 -I ../scripts/nbs.py nbs.txt nbs.json
python3 -I ../scripts/cnae.py ../fontes/cnae-subclasses-2.3.xlsx cnae.json
pdftotext -layout ../fontes/decreto-12955-2026-regulamento-cbs.pdf cbs.txt
python3 -I ../scripts/cbs_arts.py cbs.txt cbs_arts.json
python3 -I ../scripts/cbs_anexos.py ../fontes/decreto-12955-2026-regulamento-cbs.pdf cbs_anx.json
python3 -I ../scripts/build.py
python3 -I ../scripts/corpus.py lc.txt reg_arts.json cbs_arts.json data.json ../scripts/template.html corpus.json
cd ..
python3 -I -c "
t=open('scripts/template.html').read(); d=open('dados/data.json').read().replace('</','<\\\\/')
pr=open('scripts/precificador.js').read(); pl=open('scripts/planilha.js').read()
open('dados/aberto.html','w').write(t.replace('/*__PRECIFICADOR__*/',pr).replace('/*__PLANILHA__*/',pl).replace('__DATA__',d))"
# O site publicado é só a tela de login com o conteúdo criptografado (scripts/proteger.mjs).
# Precisa do e-mail e da senha de um acesso cadastrado; eles NÃO ficam no repositório.
if [ -z "${EMAIL_ACESSO:-}" ] || [ -z "${SENHA_ACESSO:-}" ]; then
  echo "Informe EMAIL_ACESSO e SENHA_ACESSO de um acesso cadastrado. O index.html NÃO foi atualizado."; exit 1
fi
node scripts/proteger.mjs dados/aberto.html index.html acesso.json
node scripts/proteger.mjs --corpus dados/corpus.json corpus.bin acesso.json
echo "index.html (protegido) gerado. Versão aberta para conferência: dados/aberto.html (fora do git)."
