# Separa o regulamento da CBS (Decreto nº 12.955/2026, texto consolidado do Planalto) em artigos.
# No texto consolidado a redação antiga aparece riscada, e a extração perde o risco: quando um dispositivo
# tem "(Redação dada pelo ...)", a versão anterior com o mesmo rótulo é descartada; o revogado vira só a nota.
import re, json, sys
src = open(sys.argv[1]).read().replace("\f", "\n")
lines = [l for l in src.split("\n") if not re.search(r"planalto\.gov\.br|\d{2}/\d{2}/\d{4}, \d{2}:\d{2}\s+d12955", l)]
txt = "\n".join(l for l in lines if l.strip())   # sem linhas vazias: a quebra de página não separa um dispositivo em dois
txt = txt[:txt.find("\n ANEXO I\n") if "\n ANEXO I\n" in txt else len(txt)]
fim = re.search(r"\n\s+ANEXO I\s*\n", txt)
if fim: txt = txt[:fim.start()]
txt = re.sub(r"[ \t]+", " ", txt)
# junta linhas quebradas no meio da frase
txt = re.sub(r"(?<![.;:])\n (?!(Art\. \d|§|[IVXL]+ -|[a-z]\)|Parágrafo|\d+\.|CAPÍTULO|Seção|Subseção|TÍTULO|LIVRO))", " ", txt)
partes = re.split(r"\n ?(?=Art\. \d+(?:-[A-Z])?(?:º|\.)? )", txt)
ROT = re.compile(r"^ ?(Art\. \d+(?:-[A-Z])?(?:º|\.)?|§ ?\d+º?(?:-[A-Z])?\.?|Parágrafo único\.?|[IVXL]+ ?-|[a-z]\)|\d+\.)")
NOTA = re.compile(r"^((ou|e) )?\((Redação dada|Incluíd[oa]|Renumerad[oa]|Revogad[oa]) pel[oa] ")
def limpa(corpo):
    # a nota "(Redação dada pelo Decreto ...)" às vezes fica numa linha própria: junta à linha do dispositivo
    linhas = []
    for p in corpo.split("\n"):
        p = p.strip()
        if not p: continue
        if (NOTA.match(p) or re.match(r"^(nº )?[\d.]+, de \d{4}\)", p)) and linhas: linhas[-1] += " " + p
        else: linhas.append(p)
    out = []
    for p in linhas:
        m = ROT.match(p)
        nova = re.search(r"\(Redação dada pel[oa] Decreto", p)
        if nova and m and out:
            rot = m.group(1).replace(" ", "")
            for k in range(len(out) - 1, max(-1, len(out) - 4), -1):
                m2 = ROT.match(out[k])
                if m2 and m2.group(1).replace(" ", "") == rot and "Redação dada" not in out[k]:
                    del out[k]; break
        if re.search(r"\(Revogad[oa] pel[oa] Decreto", p) and m:
            p = m.group(1) + " (Revogado pelo Decreto nº 13.194/2026)"
        out.append(p)
    return "\n".join(out)
arts = {}
for p in partes:
    m = re.match(r"Art\. (\d+(?:-[A-Z])?)(?:º|\.)? ", p)
    if not m or m.group(1) in arts: continue
    corpo = re.split(r"\n ?(?:CAPÍTULO|Seção|Subseção|TÍTULO|LIVRO) [IVXL]+", p)[0]
    arts[m.group(1)] = limpa(corpo)
json.dump(arts, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
print(len(arts), "artigos")
