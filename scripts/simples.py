# Lê do texto da LC 214/2025 (lc.txt) as tabelas do Simples Nacional para 2027 e 2028 (novos Anexos I a V da LC 123,
# dados pelos Anexos XVIII a XXII da LC 214, com a redação da LC 227/2026) e os valores fixos do MEI (Anexo VII).
import re, json, sys
lc_txt, saida = sys.argv[1:3]
L = open(lc_txt).read().replace("\f", "\n").split("\n")
num = lambda s: float(s.replace(".", "").replace(",", "."))
NOMES = {"I": "Comércio", "II": "Indústria", "III": "Serviços e locação de bens móveis (Anexo III)",
         "IV": "Serviços do § 5º-C do art. 18 da LC 123 (Anexo IV)",
         "V": "Serviços do § 5º-I do art. 18 da LC 123 (Anexo V)"}
anexos = {}
for i, l in enumerate(L):
    m = re.match(r"\s*Alíquotas e Partilha do Simples Nacional", l)
    if not m or "Para os anos-calendário 2027 e 2028" not in " ".join(L[i:i + 6]): continue
    rom = next(re.search(r"ANEXO (I{1,3}|IV|V)\s*$", L[k]).group(1) for k in range(i, i - 6, -1) if re.search(r"ANEXO (I{1,3}|IV|V)\s*$", L[k]))
    faixas, cols, part, k = [], None, [], i
    while len(faixas) < 6:
        k += 1; m = re.match(r"\s*(\d)[ªa] Faixa\s+(.*?)\s+(\d+,\d+)%\s+([\d.]+,\d+|-|–)\s*$", L[k])
        if m: faixas.append({"aliq": num(m.group(3)) / 100, "ded": 0.0 if m.group(4) in "-–" else num(m.group(4)), "txt": m.group(2).strip()})
    while cols is None:
        k += 1
        if re.match(r"\s*IRPJ\s+CSLL", L[k]): cols = re.findall(r"IRPJ|CSLL|CBS|CPP|IPI|ICMS|ISS|IBS", L[k])
    while len(part) < 6:
        k += 1; m = re.match(r"\s*(\d)[ªa] Faixa\s+(.*)$", L[k])
        if m:
            v = [num(x) / 100 for x in re.findall(r"(\d+,\d+)%", m.group(2))]
            part.append(dict(zip(cols, v)))
    nota = ""
    for j in range(k, k + 25):
        if "O percentual efetivo máximo devido ao ISS será de 5%" in L[j]:
            lim = re.search(r"superior a ([\d,]+)%", " ".join(L[j:j + 4])).group(1)
            bloco = " ".join(L[j:j + 14]); per = re.findall(r"(?:x|-\s*5%\)\s*x)\s*(\d+,\d+)%", bloco)
            nota = {"limite": num(lim) / 100, "pct": [num(x) / 100 for x in per]}
            break
    anexos[rom] = {"nome": NOMES[rom], "faixas": faixas, "cols": cols, "partilha": part, "iss5": nota}
# MEI (Anexo VII da LC 123): valores fixos de ICMS, ISS, CBS e IBS por ano
mei = []
for i, l in enumerate(L):
    if "Valores fixos do Microempreendedor Individual (MEI)" in l:
        for k in range(i, min(i + 60, len(L) - 5)):
            m = re.search(r"(Para os anos-calendário 2027 e 2028|Para o ano-calendário (\d{4})|A partir do ano-calendário (\d{4}))", L[k])
            if m:
                cab = next(L[j] for j in range(k + 1, k + 4) if "CBS" in L[j]); vals = next(L[j] for j in range(k + 1, k + 5) if "R$" in L[j])
                mei.append({"periodo": m.group(1).replace("Para os anos-calendário", "").replace("Para o ano-calendário", "").replace("A partir do ano-calendário", "a partir de").strip(),
                            "cols": cab.split(), "vals": [num(x) for x in re.findall(r"R\$ ?([\d,]+)", vals)]})
        break
# 5ª faixa dos Anexos III e IV: ISS limitado a 5% da receita; acima do limite, o restante da alíquota efetiva
# é repartido pelos percentuais abaixo (texto da lei, conferido no assert)
ISS5 = {"III": {"limite": 0.1492537, "pct": {"IRPJ": 0.0602, "CSLL": 0.0526, "CBS": 0.2320, "CPP": 0.6526, "IBS": 0.0026}},
        "IV": {"limite": 0.125, "pct": {"IRPJ": 0.3133, "CSLL": 0.3200, "CBS": 0.3627, "IBS": 0.0040}}}
txt = " ".join(L)
for rom, r in ISS5.items():
    assert anexos[rom]["iss5"] and abs(anexos[rom]["iss5"]["limite"] - r["limite"]) < 1e-9, rom
    for v in r["pct"].values(): assert f"{v*100:.2f}".replace(".", ",") + "%" in txt, (rom, v)
    assert abs(sum(r["pct"].values()) - 1) < 1e-9, rom
    anexos[rom]["iss5"] = r
json.dump({"anexos": anexos, "mei": mei}, open(saida, "w"), ensure_ascii=False, indent=1)
print({k: (len(v["faixas"]), v["cols"], bool(v["iss5"])) for k, v in anexos.items()}, len(mei), "períodos MEI")
