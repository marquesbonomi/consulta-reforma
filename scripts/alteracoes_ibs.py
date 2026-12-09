# Aplica ao texto dos artigos do regulamento do IBS (reg_arts.json) as alterações da Resolução CGIBS nº 23/2026.
# Não há texto consolidado oficial: para cada artigo alterado, mostra primeiro a nova redação dos dispositivos
# (como publicada; "......" = parte que não mudou) e depois o texto original da Resolução CGIBS nº 6/2026.
# Artigos incluídos (ex.: 312-A) entram só com a nova redação. Dispositivos revogados recebem aviso.
import json, re, subprocess, sys
arts_json, pdf = sys.argv[1:3]
NOME = "Resolução CGIBS nº 23, de 02/12/2026"
txt = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout.replace("\f", "\n")
ls = [l.strip() for l in txt.split("\n") if l.strip() and not re.fullmatch(r"\d+", l.strip())]
ini = next(i for i, l in enumerate(ls) if l.startswith("Art. 1º A Resolução CGIBS nº 6"))
fim = next(i for i, l in enumerate(ls) if l.startswith("Art. 2º Ficam revogados"))
fim3 = next(i for i, l in enumerate(ls) if l.startswith("Art. 3º Esta Resolução"))
corpo, revog = ls[ini + 2:fim], ls[fim:fim3]
vig = " ".join(ls[fim3:fim3 + 6])
blocos, cur = {}, None
for l in corpo:
    # novo bloco: "Art. N" entre aspas, ou sem aspas quando é artigo incluído logo após um título de seção (ex.: Art. 145-A)
    m = re.match(r'^([“"]?)Art\. (\d+(?:-[A-Z])?)(?:º)?\.?\s', l)
    if m and (m.group(1) or "-" in m.group(2)) and m.group(2) != cur:
        cur = m.group(2); blocos.setdefault(cur, [])
    if cur: blocos[cur].append(l)
def junta(b):
    t = "\n".join(b)
    return re.sub(r"(?<![.;:)])\n(?![“\"]?(§|[IVXL]+ ?[-–]|[a-z]\)|Parágrafo|Art\.|\.{5}))", " ", t)
efeito = {}
for a in ("515", "525", "526"): efeito[a] = "Produz efeitos a partir de 1º/01/2027 (Resolução CGIBS nº 23/2026, art. 3º, I)."
for a in ("517", "518", "528", "529", "535", "536-A", "555", "562"): efeito[a] = "Produz efeitos a partir de 1º/01/2029 (Resolução CGIBS nº 23/2026, art. 3º, II)."
REV = {"310": "o § 5º", "319": "o § 4º", "323": "os §§ 5º e 6º", "329": "o inciso II do § 1º"}
arts = json.load(open(arts_json))
for a, b in blocos.items():
    nota = f"[ALTERADO PELA {NOME.upper()}] Nova redação dos dispositivos alterados (\"......\" indica parte que não mudou):\n{junta(b)}"
    if a in efeito: nota += "\n" + efeito[a]
    if a in REV: nota += f"\nRevogado {REV[a]} deste artigo (Resolução CGIBS nº 23/2026, art. 2º)."
    arts[a] = nota + ("\n\nTEXTO ORIGINAL (Resolução CGIBS nº 6/2026):\n" + arts[a] if a in arts else "\n(Artigo incluído pela Resolução CGIBS nº 23/2026.)")
for a, d in REV.items():
    if a not in blocos and a in arts:
        arts[a] = f"[ALTERADO PELA {NOME.upper()}] Revogado {d} deste artigo (art. 2º da Resolução).\n\nTEXTO ORIGINAL (Resolução CGIBS nº 6/2026):\n" + arts[a]
json.dump(arts, open(arts_json, "w"), ensure_ascii=False)
print(len(blocos), "artigos alterados ou incluídos pela Res. CGIBS 23/2026;", sum(1 for a in REV if a not in blocos), "só com revogação")
