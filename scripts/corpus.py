# Monta a base de busca do chat (dados/corpus.json): LC 214 e regulamentos artigo por artigo,
# itens dos anexos, atividades e os textos das abas informativas. Cada trecho tem a sua referência.
import json, re, sys, html
lc_txt, reg_arts, cbs_arts, data_json, template, saida = sys.argv[1:7]
docs = []
def add(ref, texto, lim=2400):
    texto = re.sub(r"[ \t]+", " ", texto).strip()
    if not texto: return
    if len(texto) <= lim:
        docs.append({"ref": ref, "t": texto}); return
    # artigos longos: partes de até ~lim caracteres, quebrando em parágrafos
    partes, atual = [], ""
    for par in texto.split("\n"):
        if len(atual) + len(par) > lim and atual: partes.append(atual); atual = ""
        atual += par + "\n"
    if atual.strip(): partes.append(atual)
    for k, p in enumerate(partes, 1):
        docs.append({"ref": f"{ref} (parte {k}/{len(partes)})", "t": p.strip()})

# ---- LC 214/2025: artigos em ordem crescente (artigos citados de outras leis ficam dentro do artigo da LC) ----
linhas = open(lc_txt).read().replace("\f", "\n").split("\n")
fim = next(i for i, l in enumerate(linhas) if re.fullmatch(r"\s*ANEXO I\s*", l))
corpo = [l for l in linhas[:fim] if l.strip() and not re.fullmatch(r"\s*\d{1,3}\s*", l)]
ART = re.compile(r"^\s*Art\. (\d+)(?:º|°)?(-[A-Z])?\.? ")
arts, cur, ultimo = {}, None, 0
for l in corpo:
    m = ART.match(l)
    if m:
        n = int(m.group(1)); chave = m.group(1) + (m.group(2) or "")
        if n >= ultimo and chave not in arts:
            cur = chave; ultimo = n; arts[cur] = []
    if cur: arts[cur].append(l.strip())
for k, ls in arts.items():
    t = "\n".join(ls)
    t = re.sub(r"(?<![.;:])\n(?!(§|[IVXL]+ ?-|[a-z]\)|Parágrafo|Art\.))", " ", t)
    add(f"LC 214/2025, art. {k}", t)
n_lc = len(arts)

# ---- regulamentos (mesma numeração de artigos) ----
for k, t in json.load(open(reg_arts)).items(): add(f"Regulamento do IBS (Resolução CGIBS nº 6/2026{', alterado pela Resolução CGIBS nº 23/2026' if t.startswith('[ALTERADO') else ''}), art. {k}", t)
for k, t in json.load(open(cbs_arts)).items(): add(f"Regulamento da CBS (Decreto nº 12.955/2026), art. {k}", t)

# ---- itens de anexos, atividades e normas ----
d = json.load(open(data_json))
F = d["fontes"]
for i in d["itens"]:
    f = F[i["a"]]
    onde = f"LC 214/2025, Anexo {i['a']}" if re.fullmatch(r"[IVX]+", i["a"]) else (f.get("rot") or f["tit"])
    cod = " ".join(c for _, c in i["p"])
    add(f"{onde}, item {i['n']}", f"{f['tit']} — tratamento: {f['trat']}" + (f" (redução de {int(round(f['red']*100))}%)" if f.get('red') else "")
        + (f". Condição: {f['cond']}" if f.get('cond') else "") + f".\nItem {i['n']}: {i['d']}" + (f"\nCódigos: {cod}" if cod else "")
        + f"\nBase: LC 214/2025, art. {f['lc']}" + (f"; regulamentos do IBS e da CBS, art. {f['reg']}" if f['reg'] != '—' else ""))
for a in d["ativ"]:
    add(f"Consulta – {a['t']}", f"{a['t']} — tratamento: {a['trat']}" + (f" (redução de {int(round(a['red']*100))}%)" if a.get('red') else "")
        + (f"\n{a['obs']}" if a.get('obs') else "") + (f"\nVigência: {a['vig']}" if a.get('vig') else "") + (f"\nAtualização: {a['aviso']}" if a.get('aviso') else "")
        + f"\nBase: LC 214/2025, art. {a['lc']}" + (f"; regulamentos do IBS e da CBS, art. {a['reg']}" if a['reg'] != '—' else ""))
add("Consulta – Normas consideradas", "\n".join(f"{n} — {desc} ({st})" for n, desc, st in d["normas"]), lim=6000)

# ---- textos das abas informativas (crédito do estoque, prazos, regulamento CBS) ----
t = open(template).read()
for aba, nome in [("v-estoque", "Crédito do estoque"), ("v-prazos", "Prazos e obrigações"), ("v-cbs", "Regulamento CBS (Decreto nº 13.194/2026)")]:
    i = t.index(f'<div id="{aba}"'); j = t.index('<div id="v-', i + 10)
    for sec in re.findall(r"<section>(.*?)</section>", t[i:j], re.S):
        h = re.search(r"<h2>(.*?)</h2>", sec)
        txt = re.sub(r"<(br|/p|/li|/h2|/h3|/tr)>", "\n", sec); txt = html.unescape(re.sub(r"<[^>]+>", " ", txt))
        txt = "\n".join(re.sub(r"\s+", " ", x).strip() for x in txt.split("\n") if x.strip())
        add(f"Consulta – aba {nome}: {html.unescape(re.sub('<[^>]+>', '', h.group(1))) if h else ''}", txt, lim=4000)

# ---- cartilhas oficiais da Receita Federal (fontes/cartilhas), página por página ----
import subprocess, os
CARTILHAS = {
    "rfb-2026-12-cartilha-cashback.pdf": "Cartilha RFB – Cashback: imposto de volta para as famílias (02/12/2026)",
    "rfb-2026-12-cartilha-medicamentos-saude-menstrual.pdf": "Cartilha RFB – O que muda para medicamentos e saúde menstrual (dez/2026)",
    "rfb-2026-12-cartilha-locacao-imoveis.pdf": "Cartilha RFB – Locação de imóveis: o que muda com o IBS e a CBS (dez/2026)",
    "cgibs-cartilha-apuracao-ibs-vol-1.pdf": "Cartilha CGIBS – Apuração do IBS, volume 1 (efeitos dos documentos fiscais na apuração assistida, 2025)",
    "cgibs-cartilha-apuracao-ibs-vol-2.pdf": "Cartilha CGIBS – Apuração do IBS, volume 2 (jan/2026)",
}
pasta = os.path.join(os.path.dirname(os.path.abspath(template)), "..", "fontes", "cartilhas")
for arq, nome in CARTILHAS.items():
    txt = subprocess.run(["pdftotext", "-layout", os.path.join(pasta, arq), "-"], capture_output=True, text=True, check=True).stdout
    for k, pag in enumerate(txt.split("\f"), 1):
        ls = [re.sub(r"\s+", " ", l).strip(" ›") for l in pag.split("\n")]
        ls = [l for l in ls if len(l) > 3 and not l.startswith("Sumário ") and not re.fullmatch(r"Receita Federal( \d+ / \d+)?", l)]  # > 3: tira a marca-d'água vertical
        if ls: add(f"{nome}, p. {k}", "\n".join(ls), lim=4000)

# ---- Simples Nacional: tabelas de 2027 e 2028 (simples.json, lido do texto da LC 214) ----
if os.path.exists("simples.json"):
    S = json.load(open("simples.json")); pc = lambda v: f"{v*100:.2f}".replace(".", ",") + "%"
    for rom, a in S["anexos"].items():
        linhas = [f"Simples Nacional, Anexo {rom} da LC 123 ({a['nome']}), anos-calendário 2027 e 2028 (LC 214/2025, com a redação da LC 227/2026)."]
        for k, (f, p) in enumerate(zip(a["faixas"], a["partilha"]), 1):
            linhas.append(f"{k}ª faixa ({f['txt']}): alíquota nominal {pc(f['aliq'])}, valor a deduzir R$ {f['ded']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                          + "; repartição: " + ", ".join(f"{t} {pc(v)}" for t, v in p.items()))
        if a.get("iss5"): linhas.append(f"5ª faixa: ISS limitado a 5% da receita; com alíquota efetiva acima de {pc(a['iss5']['limite'])}, o restante (alíquota efetiva - 5%) é repartido: " + ", ".join(f"{t} {pc(v)}" for t, v in a["iss5"]["pct"].items()))
        linhas.append("Alíquota efetiva = (receita bruta dos últimos 12 meses x alíquota nominal - valor a deduzir) / receita bruta dos últimos 12 meses (LC 123, art. 18, § 1º-A).")
        add(f"LC 214/2025 – Simples Nacional 2027 e 2028, Anexo {rom} da LC 123 ({a['nome'][:40]})", "\n".join(linhas), lim=4000)
    add("LC 214/2025 – MEI: valores fixos mensais de ICMS, ISS, CBS e IBS (Anexo VII da LC 123)", "\n".join(
        f"{m['periodo']}: " + ", ".join(f"{c} R$ {v:.3f}".replace(".", ",").rstrip("0").rstrip(",") for c, v in zip(m["cols"], m["vals"])) for m in S["mei"]))

# ---- notícias oficiais guardadas em texto (fontes/noticias/*.txt): 1ª linha = fonte, 2ª = título ----
pn = os.path.join(os.path.dirname(os.path.abspath(template)), "..", "fontes", "noticias")
for arq in sorted(os.listdir(pn)):
    if arq.endswith(".txt"):
        ls = [l.strip() for l in open(os.path.join(pn, arq), encoding="utf-8") if l.strip()]
        fonte = ls[0].replace("Fonte: ", "").split(",")[0] if ls and ls[0].startswith("Fonte:") else "Notícia oficial"
        add(f"Notícia {fonte} – {ls[1][:90] if len(ls) > 1 else arq}", "\n".join(ls), lim=4000)

# ---- EC 132/2023, LC 227/2026 e portarias (fontes/legislacao), artigo por artigo ----
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import legislacao
for ref, txt in legislacao.trechos(os.path.join(os.path.dirname(os.path.abspath(template)), "..", "fontes", "legislacao")):
    add(ref, txt)

json.dump(docs, open(saida, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(docs), "trechos;", n_lc, "artigos da LC 214;", round(sum(len(x["t"]) for x in docs) / 1e6, 2), "milhões de caracteres")
