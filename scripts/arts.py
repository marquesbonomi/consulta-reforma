import re, json, sys
src=open(sys.argv[1]).read()
lines=[l for l in src.split("\n") if not re.fullmatch(r"\s*\d{1,3}\s*", l)]
# skip sumário: start at second occurrence of the doc title
txt="\n".join(lines)
start=txt.find("LIVRO I - DAS NORMAS COMUNS", txt.find("LIVRO II - DAS NORMAS ESPECÍFICAS")+10)
txt=txt[start:]
txt=re.sub(r"[ \t]+"," ",txt)
parts=re.split(r"\n ?(?=Art\. \d+(?:-[A-Z])?(?:º|\.) )", txt)
arts={}
for p in parts:
    m=re.match(r"Art\. (\d+(?:-[A-Z])?)(?:º|\.) ", p)
    if m and m.group(1) not in arts:
        body=re.split(r"\n ?(?:CAPÍTULO|Seção|Subseção|TÍTULO|LIVRO) [IVXL]+ -", p)[0]
        body=re.sub(r"(?<![.;:])\n(?![ ]?(§|[IVXL]+ -|[a-z]\)|Parágrafo))"," ",body)
        arts[m.group(1)]=re.sub(r" +"," ",body).strip()
# o art. 1º fica antes do ponto de partida acima (logo após o sumário): busca à parte
if "1" not in arts:
    m1=re.search(r"\n\s*(Art\. 1º .*?)\n\s*Art\. 2º ", src, re.S)
    if m1: m1t=re.split(r"\n\s*(?:LIVRO|TÍTULO|CAPÍTULO) [IVXL]+ -", m1.group(1))[0]; arts={"1":re.sub(r"(?<![.;:])\n(?![ ]?(§|[IVXL]+ -|[a-z]\)|Parágrafo))"," ",re.sub(r"[ \t]+"," ",m1t)).strip(), **arts}
json.dump(arts, open(sys.argv[2],"w"), ensure_ascii=False, indent=0)
print(len(arts), min(map(lambda k:int(k.split('-')[0]),arts)), max(map(lambda k:int(k.split('-')[0]),arts)))
