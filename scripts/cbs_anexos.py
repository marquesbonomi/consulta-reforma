# Extrai as listas de NCM dos Anexos III, IV e V do regulamento da CBS (Decreto nº 12.955/2026).
import pdfplumber, sys, json, re
pdf = pdfplumber.open(sys.argv[1])
rows = []
for i, p in enumerate(pdf.pages):
    if i < 240: continue
    for t in p.extract_tables():
        for r in t: rows.append([(c or "").replace("\n", " ").strip() for c in r])
# fatia por cabeçalho: Anexo II (Repetro) vem antes; Anexo III tem cabeçalho ITEM/DESCRIÇÃO/NCM;
# Anexo IV tem ITEM/NCM/DESCRIÇÃO; Anexo V Tabela I e II voltam a ITEM/DESCRIÇÃO/NCM
cab = [k for k, r in enumerate(rows) if r and r[0] == "ITEM"]
def bloco(a, b): return [r for r in rows[a + 1:b] if r and r[0] != "ITEM"]
ordem = [(k, tuple(rows[k][1:3])) for k in cab]
i3 = next(k for k, h in ordem if h == ("DESCRIÇÃO", "NCM/SH"))
i4 = next(k for k, h in ordem if h == ("NCM/SH", "DESCRIÇÃO"))
iv = [k for k, h in ordem if h == ("DESCRIÇÃO", "NCM/SH") and k > i4]
itens = {"III": [], "IV": [], "V1": [], "V2": []}
def junta(lst, desc_col, ncm_col, src):
    for r in src:
        n = r[0].strip(); d = r[desc_col]; c = r[ncm_col]
        if not n and lst: lst[-1][1] = (lst[-1][1] + " " + d).strip(); lst[-1][2] = (lst[-1][2] + " " + c).strip(); continue
        lst.append([n, d, c])
junta(itens["III"], 1, 2, bloco(i3, i4))
junta(itens["IV"], 2, 1, bloco(i4, iv[0]))
# Tabela I do Anexo V vai até a linha do item 50; a Tabela II recomeça no item 1
v = bloco(iv[0], len(rows))
corte = next(k for k, r in enumerate(v) if r[0] == "1" and k > 0)
junta(itens["V1"], 1, 2, v[:corte]); junta(itens["V2"], 1, 2, v[corte:])
# itens que caem em quebra de página e o leitor de tabelas perde (conferidos no texto do decreto)
FALTA = {"III": ["4", "Cábreas; Guindastes, incluídos os de cabo; Pontes rolantes, pórticos de descarga ou de movimentação, pontes-guindastes, carros-pórticos e carros-guindastes",
                 "8426.11.00 8426.12.00 8426.19.00 8426.20.00 8426.30.00 8426.41.10 8426.41.90 8426.49.00 8426.91.00 8426.99.00"],
         "IV": ["14", "Navios de guerra", "8906.10.00"],
         "V1": ["38", "Partes de máquinas ou aparelhos para avicultura", "8436.91.00"]}
for k, it in FALTA.items():
    lst = itens[k]
    if not any(x[0] == it[0] for x in lst): lst.append(it)
    lst[:] = [x for x in lst if x[0]]
    lst.sort(key=lambda x: int(x[0]))
for k, lst in itens.items():
    nums = [int(x[0]) for x in lst]
    assert nums == list(range(1, len(lst) + 1)), (k, nums)
json.dump(itens, open(sys.argv[2], "w"), ensure_ascii=False)
print({k: len(v) for k, v in itens.items()})
