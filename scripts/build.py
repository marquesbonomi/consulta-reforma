import json, re
rows = json.load(open("rows.json"))
arts = json.load(open("reg_arts.json"))
carts = json.load(open("cbs_arts.json"))   # regulamento da CBS (Decreto nº 12.955/2026), mesma numeração do regulamento do IBS

ANEXOS = [  # (romano, idx inicio em rows, tratamento, reducao, art LC, art Reg, titulo curto)
 ("I",0,"zero",1.0,"125","199","Cesta Básica Nacional de Alimentos"),
 ("II",28,"red60",.6,"129","204","Serviços de educação"),
 ("III",38,"red60",.6,"130","205","Serviços de saúde"),
 ("IV",70,"red60",.6,"131","206","Dispositivos médicos"),
 ("V",182,"red60",.6,"132","207","Dispositivos de acessibilidade (PcD)"),
 ("VI",213,"red60",.6,"133, § 1º","208, § 1º","Nutrição enteral/parenteral e fórmulas para erros inatos do metabolismo"),
 ("VII",295,"red60",.6,"135","210","Alimentos destinados ao consumo humano"),
 ("VIII",313,"red60",.6,"136","211","Higiene pessoal e limpeza (baixa renda)"),
 ("IX",322,"red60",.6,"138","213","Insumos agropecuários e aquícolas"),
 ("X",361,"red60",.6,"139","215","Produções artísticas, culturais, de eventos, jornalísticas e audiovisuais"),
 ("XI",421,"red60",.6,"142","218","Soberania, segurança nacional, da informação e cibernética"),
 ("XII",469,"zero",1.0,"144","220","Dispositivos médicos (alíquota zero)"),
 ("XIII",492,"zero",1.0,"145","221","Dispositivos de acessibilidade PcD (alíquota zero)"),
 ("XV",501,"zero",1.0,"148","224","Produtos hortícolas, frutas e ovos"),
]
ENDS = [a[1] for a in ANEXOS[1:]] + [509]

NBS = r"(?<![\d.])1\.\d{4}(?:\.\d{1,2}){0,2}(?![\d])"
NCM = r"(?<![\d.])(?:\d{4}\.\d{4}|\d{4}(?:\.\d{1,2}){1,2}|\d{2}\.\d{2}(?:\.\d{2}){0,2})(?![\d])"
BARE = r"(?<![\d.])\d{4}(?![\d.])"

def codes(text, bare=False):
    out=[]
    for m in re.finditer(NBS, text): out.append(("nbs", m.group(0)))
    t = re.sub(NBS, " ", text)
    for m in re.finditer(NCM, t): out.append(("ncm", m.group(0)))
    if bare:
        t2 = re.sub(NCM, " ", t)
        for m in re.finditer(BARE, t2): out.append(("ncm", m.group(0)))
    for m in re.finditer(r"[Cc]apítulos? ((?:\d{1,2}(?:, | e )?)+)", text):
        for n in re.findall(r"\d{1,2}", m.group(1)): out.append(("ncm", n.zfill(2)))
    return out

def split_pos_exc(text, bare=False):
    pos, exc = [], []
    text = re.sub(r"\((exceto[^()\d]*)\)", lambda m: "("+m.group(1).replace("exceto","excl.")+")", text)
    for seg in text.split(";"):
        i = seg.find("exceto")
        if i < 0: pos += codes(seg, bare)
        else:
            pos += codes(seg[:i], bare); exc += codes(seg[i:], bare)
    return pos, exc

def norm(c): return re.sub(r"\D","",c)

itens=[]
for (rom,ini,trat,red,lc,reg,tit),fim in zip(ANEXOS,ENDS):
    cur=None; grupo=""
    for r in rows[ini+1:fim]:
        n=r[1].replace(" ",""); d=r[2] if len(r)>2 else ""; c=r[3] if len(r)>3 else ""
        if n=="":
            if cur: cur["d"]=(cur["d"]+" "+d).strip(); cur["cc"]=(cur["cc"]+" "+c).strip()
            continue
        if d.isupper() and not c:   # cabeçalho de grupo (ex.: "1 - ACESSÓRIOS...")
            grupo=d.capitalize(); cur=None; continue
        cur={"a":rom,"n":n,"d":d,"cc":c,"g":grupo}; itens.append(cur)
for it in itens:
    p1,e1 = split_pos_exc(it["d"])
    p2,e2 = split_pos_exc(it["cc"], bare=True)
    seen=set(); P=[]
    for k,v in p1+p2:
        if (k,norm(v)) not in seen: seen.add((k,norm(v))); P.append([k,v])
    X=[[k,v] for k,v in e1+e2]
    it["p"]=P; it["x"]=X
    it["pend"]= "pendente" in it["cc"]
    del it["cc"]

# Imposto Seletivo (Anexo XVII)
IS=[]
r=rows[559:]
for i in range(0,len(r)-1,2):
    lab=r[i][1]; txt=r[i+1][1]
    p,e=split_pos_exc(txt, bare=True)
    IS.append({"a":"XVII","n":str(i//2+1),"d":lab+": "+txt,"g":"Imposto Seletivo","p":[list(x) for x in p],"x":[list(x) for x in e],"pend":False})
itens+=IS
# saúde menstrual (art. 223 Reg / 147 LC) tem NCM no próprio artigo
itens.append({"a":"art223","n":"1","d":"Tampões higiênicos, absorventes higiênicos internos ou externos (descartáveis ou reutilizáveis), calcinhas absorventes e coletores menstruais, do código 9619.00.00 da NCM/SH, que atendam às normas da Anvisa","g":"","p":[["ncm","9619.00.00"]],"x":[],"pend":False})

def art(n, lim=2200, fonte=None):
    t=(fonte if fonte is not None else arts).get(n,"")
    m=re.search(r"\n ?Art\. \d+", t[10:]);  t=t[:m.start()+10] if m else t
    return t[:lim]+(" […]" if len(t)>lim else "")

FONTES={a[0]:{"trat":a[2],"red":a[3],"lc":a[4],"reg":a[5],"tit":a[6]} for a in ANEXOS}
for i_ in IS:
    if i_["n"]=="5": i_["kw"]="refrigerante refrigerantes refresco bebida açucarada"
FONTES["XVII"]={"trat":"is","red":0,"lc":"409","reg":"—","tit":"Bens sujeitos ao Imposto Seletivo"}
FONTES["art223"]={"trat":"zero","red":1.0,"lc":"147","reg":"223","tit":"Cuidados básicos à saúde menstrual"}
for k,f in FONTES.items():
    f["texto"]=art(f["reg"].split(",")[0]) if f["reg"]!="—" else ""
    f["textoc"]=art(f["reg"].split(",")[0], fonte=carts) if f["reg"]!="—" else ""

# ---- Anexos do regulamento da CBS com benefícios condicionados (valem para IBS e CBS: LC 214, arts. 105, 109 e 110) ----
CANX=json.load(open("cbs_anx.json"))
CFONTES={
 "R3":("III","susp",None,"105","186","Reporto: bens para portos e ferrovias, com suspensão","Só para beneficiário do Reporto, em bens do ativo imobilizado usados nos serviços portuários e ferroviários do art. 186; a suspensão vira alíquota zero após 5 anos. Compras até 31/12/2028; Simples Nacional não pode aderir."),
 "R4":("IV","susp",None,"109","196","Bens de capital com suspensão na venda a contribuinte do regime regular","Só quando o comprador é contribuinte do regime regular (inclusive Simples inscrito no regime regular) e incorpora o bem ao ativo imobilizado; aí a suspensão vira alíquota zero."),
 "R5a":("V, Tabela I","zero",1.0,"110","197","Tratores, máquinas e implementos agrícolas para produtor rural não contribuinte","Alíquota zero só na venda a produtor rural não contribuinte (art. 239). Na venda a outros compradores, alíquota cheia."),
 "R5b":("V, Tabela II","zero",1.0,"110","197","Veículos de carga para transportador autônomo pessoa física não contribuinte","Alíquota zero só na venda a transportador autônomo de carga pessoa física não contribuinte (art. 250). Na venda a outros compradores, alíquota cheia."),
}
CMAPA={"R3":"III","R4":"IV","R5a":"V1","R5b":"V2"}
# Anexo XI da LC 214 também é condicionado: só vale na venda à administração pública (art. 142 da LC; art. 218 dos regulamentos)
FONTES["XI"]["cond"]="Os bens e serviços deste anexo só têm a redução quando fornecidos à administração pública direta, autarquias e fundações públicas. Os serviços de segurança da informação e cibernética também têm a redução quando prestados por empresa com sócio brasileiro com pelo menos 20% do capital (art. 218, II). Nas demais vendas, alíquota cheia."
FONTES["XI"]["rot"]="Anexo XI da LC 214/2025"
for k,(rom,trat,red,lc,reg,tit,cond) in CFONTES.items():
    FONTES[k]={"trat":trat,"red":red if red is not None else 0,"lc":lc,"reg":reg,"tit":tit,"cond":cond,"rot":"Regulamento da CBS, Anexo "+rom,
               "texto":art(reg),"textoc":art(reg, fonte=carts)}
    for n,d,c in CANX[CMAPA[k]]:
        P=[["ncm",x] for x in re.findall(r"\d{4}\.\d{2}\.\d{2}|\d{4}\.\d{2}|\d{4}", c)]
        itens.append({"a":k,"n":n,"d":d,"g":"","p":P,"x":[],"pend":False})

PROF=["administradores","advogados","arquitetos e urbanistas","assistentes sociais","bibliotecários","biólogos","contabilistas (contadores e técnicos em contabilidade)","economistas","economistas domésticos","profissionais de educação física","engenheiros e agrônomos","estatísticos","médicos veterinários e zootecnistas","museólogos","químicos","profissionais de relações públicas","técnicos industriais","técnicos agrícolas"]
A=[]
def add(t,trat,red,reg,lc,kw="",regs=None,obs="",vig="",texto=None,aba=""):
    A.append({"t":t,"trat":trat,"red":red,"reg":reg,"lc":lc,"kw":kw,"obs":obs,"vig":vig,"aba":aba,"texto":texto if texto is not None else "\n\n".join(art(r) for r in (regs or [reg])),
              "textoc":"" if texto is not None else "\n\n".join(art(r, fonte=carts) for r in (regs or [reg]))})

def lc_art(n):
    t=open("lc.txt").read()
    t="\n".join(l for l in t.split("\n") if not re.fullmatch(r"\s*\d{1,3}\s*", l))
    i=t.index("Art. %s. "%n); j=t.index("Art. %d. "%(int(n)+1), i)
    body=re.split(r"\n\s*(?:CAPÍTULO|Seção|TÍTULO|LIVRO) [IVXL]+\s*\n", t[i:j])[0]
    body=re.sub(r"[ \t]+"," ",body)
    body=re.sub(r"(?<![.;:])\n(?![ ]?(§|[IVXL]+ -|[a-z]\)|Parágrafo))"," ",body)
    return re.sub(r"\n ","\n",body).strip()
LC381=lc_art("381"); LC383=lc_art("383")
KWP={"advogados":"advocacia advocatícios escritório de advocacia jurídico","contabilistas":"contabilidade contábil contador escritório contábil auditoria","arquitetos":"arquitetura projeto urbanismo","engenheiros":"engenharia agronomia","administradores":"administração consultoria em gestão","médicos":"veterinária veterinário clínica veterinária","profissionais de educação":"academia personal trainer educação física"}
for p in PROF:
    add("Serviços de "+p,"red30",.3,"202","127","profissão regulamentada conselho profissional serviço intelectual "+p+" "+" ".join(v for k,v in KWP.items() if p.startswith(k)),
        obs="Pessoa física: serviço ligado à habilitação. Pessoa jurídica: sócios habilitados no conselho, sem sócio PJ, sem participar de outra PJ e só a atividade da habilitação (art. 202, § 1º).")
add("Medicamentos registrados na Anvisa ou de farmácia de manipulação","red60",.6,"208","133","remédio farmácia drogaria medicamento",obs="Indústria/importador precisa ter compromisso com União e CGIBS ou seguir a CMED (§ 2º). Os de alíquota zero estão no art. 222.")
add("Medicamentos de alíquota zero (doenças raras, oncologia, diabetes, HIV/IST, cardiovasculares, Farmácia Popular)","zero",1.0,"222","146","remédio farmácia medicamento câncer oncologia diabetes",obs="A lista nominal é fixada por ato conjunto (art. 222, § 3º).")
add("Produtos agropecuários, aquícolas, pesqueiros, florestais e extrativistas in natura","red60",.6,"212","137","rural agro produtor in natura grão pesca peixe madeira",obs="In natura = sem industrialização e sem embalagem de apresentação (§ 1º).")
add("Comunicação institucional para a administração pública","red60",.6,"216","140","publicidade agência marketing redes sociais assessoria de imprensa governo")
add("Atividades desportivas (educação desportiva, clubes, sócio-torcedor)","red60",.6,"217","141","esporte clube academia futebol ingresso")
add("Bens e serviços de soberania e segurança nacional/cibernética","red60",.6,"218","142","segurança da informação cibernética militar defesa",obs="Ver também os itens do Anexo XI.")
add("Automóveis para PcD, TEA ou taxistas","zero",1.0,"225","149","carro veículo taxi táxi deficiência autismo",obs="Fabricação nacional, 4 portas no mínimo; demais requisitos nos arts. 225 a 231.")
add("Serviços de pesquisa e desenvolvimento de ICT sem fins lucrativos","zero",1.0,"232","156","pesquisa ciência tecnologia inovação fundação de apoio")
add("Transporte público coletivo urbano, semiurbano e metropolitano (rodoviário e metroviário)","isento",1.0,"233","157","ônibus metrô transporte urbano")
add("Reabilitação urbana de zonas históricas e áreas críticas","red60",.6,"234","158","obra imóvel centro histórico urbanismo",obs="Projeto precisa ser aprovado pela comissão tripartite (art. 235).")
add("Bens imóveis: venda, construção e demais operações","red50",.5,"379","261","imobiliária incorporação loteamento construtora construção civil obra corretagem corretor administração de imóveis venda de imóvel",regs=["379","360"],obs="Vale para venda, incorporação, loteamento, cessão de direitos, serviços de construção civil e de administração e intermediação de imóveis (art. 360). Há ainda redutores de ajuste e social na base de cálculo (arts. 364 a 378).")
add("Bens imóveis: locação, cessão onerosa e arrendamento","red70",.7,"379","261","aluguel locação imóvel administradora de imóveis",obs="Parágrafo único do art. 379.")
add("Bares, restaurantes, lanchonetes, padarias, cafeterias, sorveterias","red40",.4,"400","275","restaurante bar alimentação lanchonete padaria",regs=["396","400"],obs="Regime específico; não vale para bebidas não alcoólicas industrializadas.")
add("Hotelaria, parques de diversão e parques temáticos","red40",.4,"405","281","hotel pousada parque turismo hospedagem",regs=["402","405"])
add("Transporte coletivo intermunicipal/interestadual (rodoviário, ferroviário, hidroviário) e aéreo regional","red40",.4,"416","285 a 287","ônibus viagem passagem transporte aéreo regional carga aérea",regs=["416"],obs="Transporte público ferroviário e hidroviário urbano/metropolitano: redução de 100% (art. 416, II).")
add("Agências de turismo","regesp",None,"417","288","turismo viagem agência passagem",regs=["417","418"],obs="Regime específico: a base de cálculo exclui os valores repassados aos fornecedores intermediados.")
add("Sociedades cooperativas (operações com associados)","zero",1.0,"391","271","cooperativa cooperado associado",regs=["391","392"],obs="Regime opcional; alíquota zero só nas operações do art. 391.")
add("Serviços financeiros (crédito, câmbio, seguros, arranjos de pagamento, consórcio, fundos etc.)","regesp",None,"269","181 e 182","banco financeira seguro seguradora consórcio factoring fintech pagamento",obs="Regime específico com base de cálculo própria e alíquotas próprias.")
add("Planos de assistência à saúde","regesp",None,"330","234","plano de saúde operadora seguradora")
add("Concursos de prognósticos, apostas e fantasy sport","regesp",None,"347","244","loteria aposta bet")
add("Combustíveis (incidência monofásica)","regesp",None,"259","172","gasolina diesel etanol combustível posto",obs="Alíquota específica por unidade de medida (art. 262).")
add("Sociedade Anônima do Futebol (SAF)","regesp",None,"421","292 e 293","futebol clube SAF",regs=["421","422"],obs="Recolhimento unificado (TEF).")
add("Compra de produtor rural não contribuinte","credpres",None,"239","164 a 168","rural agro produtor crédito presumido",regs=["239","245"],obs="Produtor com receita abaixo de R$ 3,6 milhões não é contribuinte; o comprador pode ter crédito presumido (art. 245).",vig="O crédito presumido só vale a partir de 1º/01/2027 (art. 617, II, do regulamento, na redação da Resolução CGIBS nº 13/2026).")
add("Frete de transportador autônomo pessoa física ou MEI","credpres",None,"250","169","frete caminhoneiro transporte de carga crédito presumido",vig="O crédito presumido só vale a partir de 1º/01/2027 (art. 617, II, do regulamento, na redação da Resolução CGIBS nº 13/2026).")
add("Compra de resíduos para reciclagem de pessoa física ou cooperativa","credpres",None,"256","170","reciclagem sucata resíduo catador crédito presumido",vig="O crédito presumido só vale a partir de 1º/01/2027 (art. 617, II, do regulamento, na redação da Resolução CGIBS nº 13/2026).")
add("Compra de bens móveis usados de pessoa física para revenda","credpres",None,"258","171","usado seminovo revenda brechó veículo usado crédito presumido",vig="O crédito presumido só vale a partir de 1º/01/2027 (art. 617, II, do regulamento, na redação da Resolução CGIBS nº 13/2026).")
add("Crédito presumido de CBS sobre o estoque em 1º/01/2027 (9,25%)","credpres",None,"—","381","estoque inventário lucro presumido cumulativo monofásico substituição tributária pis cofins transição 9,25 crédito presumido",
    obs="Para empresas no regime regular da CBS, sobre o estoque de 1º/01/2027 que não gerou crédito de PIS/Cofins (lucro presumido/cumulativo, monofásicos e ST, ou vedação parcial). Apurar até 30/06/2027 e usar em 12 parcelas só contra a CBS. Veja a aba \"Crédito do estoque\".",
    texto=LC381+"\n\n"+LC383, aba="estoque")
add("Exportação de bens e serviços","imune",1.0,"90","79","exportação exterior",regs=["90"])
add("Imunidades (entes públicos, templos, partidos, entidades de educação e assistência sem fins lucrativos, livros, jornais etc.)","imune",1.0,"10","9º","imunidade igreja templo livro jornal partido sindicato ONG",regs=["10"])
add("Zona Franca de Manaus e Áreas de Livre Comércio","regesp",None,"432","439 e seguintes","manaus suframa zona franca área de livre comércio",regs=["432","434","516"],obs="Benefícios detalhados nos arts. 514 a 531.",vig="Parte dos benefícios tem início adiado: arts. 515, 525 e 526 a partir de 1º/01/2027; arts. 517, 518, 520 a 522, 528 e 529 a partir de 1º/01/2029 (art. 617 do regulamento, na redação da Resolução CGIBS nº 13/2026).")

NORMAS=[
 ["LC 214/2025 (texto atualizado, com a LC 227/2026)","Institui IBS, CBS e Imposto Seletivo; anexos com NCM/NBS","base"],
 ["Emenda Constitucional nº 132, de 20/12/2023","A reforma na Constituição: cria IBS, CBS e Imposto Seletivo e define a transição de 2026 a 2033. Disponível no chat","base"],
 ["LC 227, de 13/01/2026","Comitê Gestor do IBS, processo administrativo do IBS, distribuição da arrecadação, ITCMD e ajustes no Simples Nacional e em outras leis. As alterações que fez na LC 214 já estão no texto da consulta. Disponível no chat","base"],
 ["Resolução CGIBS nº 6, de 30/04/2026","Regulamento do IBS","base"],
 ["LC 214/2025, Anexos XVIII a XXII e alterações da LC 123 (Simples Nacional)","Novas tabelas do Simples Nacional para 2027 e 2028, com a parcela de CBS e IBS dentro do DAS, e valores fixos do MEI até 2033 (Anexo VII da LC 123). Ver aba Simples Nacional","aplicada"],
 ["Medida Provisória nº 1.399, de 04/11/2026","Alíquotas do Imposto Seletivo para 2027, com efeitos a partir de 02/02/2027 (bebidas açucaradas 2,6%, cervejas 4,2%, demais bebidas alcoólicas de 8% a 24%, cigarros 66,7% + R$ 3,50, outros fumígenos 37,5%, veículos, aeronaves e embarcações; bens minerais com alíquota zero até 31/12/2027; concursos de prognósticos 0,5%). Mostradas na ficha de cada NCM do Anexo XVII","aplicada"],
 ["Resolução do Senado (PRS nº 76/2026), aprovada em 09/12/2026","Alíquota de referência da CBS para 2027: 10,5%; em 2027 e 2028 a CBS é reduzida em 0,1 ponto (IBS de 0,1%), ficando em 10,4%. Redutor de 39,7% nas compras públicas. Alíquotas da tela atualizadas. Ver aba Prazos e obrigações","aplicada"],
 ["Decreto nº 13.140, de 21/10/2026","Na CBS, dispensa o nanoempreendedor (que não optar pelo regime regular) do CNPJ e da emissão de documento fiscal eletrônico (art. 1º); para o IBS, só a partir de 01/01/2029 e com manifestação favorável do CGIBS (art. 1º, parágrafo único, II). Permite que a DASN-SIMEI seja usada como documento fiscal nas vendas e serviços do MEI a consumidor final, observada a deliberação prevista na LC 123 (art. 2º). Ver aba Prazos e obrigações","aplicada"],
 ["LC 238, de 21/10/2026","Limite do MEI: R$ 110 mil em 2027 (art. 2º) e R$ 140 mil a partir de 2028 (LC 123, art. 18-A, § 1º). Muda o limite do nanoempreendedor (menos de 50% do limite do MEI, LC 214, art. 26, IV). Também perdoa dívidas do MEI com a União até 13/10/2026 e permite até 2 empregados. Ver aba Prazos e obrigações","aplicada"],
 ["Portaria Conjunta MF/CGIBS nº 7, de 30/04/2026","Reconhece como regras comuns ao IBS e à CBS as do Livro I dos dois regulamentos, no texto original de 30/04/2026; o reconhecimento não alcança alterações posteriores (art. 1º, parágrafo único). Disponível no chat","sem efeito"],
 ["Portarias RFB nº 501/2024 e nº 549/2025","Programa da Receita Federal para implantar a reforma e piloto da CBS (fase de testes com empresas). Disponíveis no chat","sem efeito"],
 ["Resolução CGIBS nº 23, de 02/12/2026","Altera o regulamento do IBS (Resolução CGIBS nº 6/2026) em 85 artigos: serviços financeiros, fundos de investimento, imóveis, cooperativas, produtor rural, documentos fiscais e DeRE, Zona Franca (parte com efeito em 2027 e 2029). Nova redação mostrada em cada artigo do regulamento do IBS","aplicada"],
 ["Resolução CGIBS nº 13, de 22/07/2026","Altera o art. 617 do regulamento: datas de início de créditos presumidos e de parte da Zona Franca","aplicada"],
 ["Decreto nº 13.194, de 02/12/2026","Altera o regulamento da CBS (Decreto nº 12.955/2026): imóveis, pagamento antecipado, documento fiscal, crédito do estoque, cooperativas, serviços financeiros, Zona Franca. Ver aba Regulamento CBS","aplicada"],
 ["Decreto nº 12.955, de 29/04/2026 (regulamento da CBS), consolidado com o Decreto nº 13.194/2026","Regulamento da CBS: texto dos artigos em cada ficha e listas de NCM dos Anexos III, IV e V (Reporto e bens de capital)","base"],
 ["Ato Conjunto RFB/CGIBS nº 7, de 11/11/2026","Altera as datas de início dos documentos fiscais eletrônicos e da DeRE (altera o Ato Conjunto nº 4/2026). Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 1, de 22/12/2025","Documentos fiscais eletrônicos do IBS e da CBS e regras de 2026: sem multa por falta dos campos de IBS/CBS até o 1º dia do 4º mês após a publicação dos regulamentos; apuração de 2026 só informativa. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 2, de 27/05/2026","Autoriza a publicação do manual de integração da plataforma do split payment (para instituições de pagamento)","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 3, de 19/06/2026","Autoriza a publicação da documentação técnica da DeRE, versão 1.1.0 (serviços financeiros, planos de saúde e apostas)","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 4, de 30/07/2026","Datas de início dos documentos fiscais eletrônicos do IBS e da CBS (alterado pelo Ato Conjunto nº 7/2026). Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 5, de 12/08/2026","Programa Nacional de Conformidade Tributária (PNCT) em 2026: adaptação assistida à emissão de documentos fiscais. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 6, de 28/08/2026","Nanoempreendedor (pessoa física com receita abaixo de 50% do limite do MEI) fica dispensado de CNPJ e de nota fiscal eletrônica até 31/12/2028, salvo se optar pelo regime regular. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 8, de 13/11/2026","Dispensa o produtor rural pessoa física e o transportador autônomo de carga, não optantes pelo regime regular, de inscrição no CNPJ de 01/01/2027 a 31/12/2028. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 9, de 01/12/2026","Programa Nacional de Conformidade Tributária (PNCT) para 2027: sem penalidade por obrigação acessória quando houver dúvida relevante e interpretação fundamentada; manifestação técnica; contador indicado. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 10, de 04/12/2026","Prazo de até 21 dias para recolher IBS e CBS na importação por remessa internacional no Regime de Tributação Simplificada (Correios e courier OEA). Ver aba Prazos e obrigações","aplicada"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 1, de 31/07/2026","Aprova e ratifica notas técnicas dos documentos fiscais eletrônicos (NF-e, NFC-e, CT-e, BP-e, NF3e, NFCom, NFGas, NFAg e NFS-e) com os campos de IBS e CBS. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 2, de 21/08/2026","Aprova documentação técnica da NF-e/NFC-e (pagamento vinculado, emissão offline, CFOP), BP-e, NFAg, NFGas e NF-e ABI. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 3, de 02/09/2026","Aprova a documentação técnica da DeRE, versão 1.2.0. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 4, de 28/08/2026","Aprova manuais da plataforma do split payment (habilitação de participantes e redes). Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 5, de 22/09/2026","Aprova manuais da plataforma do split payment (operações, integração, openAPI, tempos, redes e segurança). Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 6, de 28/09/2026","Aprova a documentação técnica da DeRE, versão 1.3. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 7, de 28/09/2026","Aprova a documentação técnica da NFS-e (NT SE/CGNFS-e nº 009 v1.01) e da NFS-e Via (NT nº 010). Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 8, de 29/09/2026","Aprova notas técnicas da NF-e/NFC-e (valor líquido, DANFE da reforma, contribuinte só de IBS/CBS, tabela cClassTrib v1.70), CT-e, NFCom, BP-e, NF3e, NFAg e NFGas. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 9, de 20/10/2026","Organiza os trabalhos conjuntos da Receita Federal e do Comitê Gestor (coordenações e grupos de trabalho)","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 10, de 29/10/2026","Aprova notas técnicas da NF-e/NFC-e (NT 2025.002 v1.53, Simples Nacional, pagamento vinculado), CT-e, NFCom, BP-e, NF3e, NFAg, NFGas, NF-e ABI e tabela cClassTrib v1.71. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 11, de 10/11/2026","Aprova a documentação técnica da Duimp (importação), layout versão 77.0.0. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 12, de 10/11/2026","Aprova a documentação técnica da Declaração de Importação de Remessa (DIR), versão 1.0. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 13, de 30/11/2026","Aprova novas versões das notas técnicas (Simples Nacional, valor líquido, pagamento vinculado), da NFS-e e da DeRE 1.4.0; adia para 14/12/2026 a entrada em produção das alterações das notas técnicas. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 14, de 03/12/2026","Aprova a NT 2025.002 v1.60 da NF-e/NFC-e, eventos da NF-e (NT 2026.011), DANFE da reforma v1.10, manual do DANFE NFC-e e QR Code e confirmação de embarque do BP-e. Ver aba Prazos e obrigações","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 11, de 09/12/2026 (publicado em 11/12/2026; retificado em 14/12/2026)","Imóvel sem valor de referência no Sinter em 31/12/2026: o redutor de ajuste pode ser fixado pelo valor de mercado estimado (laudo pela NBR 14653, valor venal de IPTU/ITBI/ITCMD/ITR ou vendas de imóveis equivalentes), informado na primeira venda a partir de 2027 na NF-e ABI. Ver aba Prazos e obrigações e ficha de venda de imóveis","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 12, de 09/12/2026","Regras de emissão de todos os documentos fiscais do IBS e da CBS (NF-e, NFC-e, NFS-e, CT-e, BP-e, NF3e, NFCom, NFGas, NFAg, NF-e de imóveis, DeRE etc.): NF-e de débito por perda de estoque, nota complementar, produtor rural, aluguel em copropriedade, condomínio, repasses a terceiros; novos prazos de cancelamento só a partir de 2028. Ver aba Prazos e obrigações; texto no chat","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 13, de 14/12/2026","Atualização pelo IPCA dos valores dos regulamentos (limite do produtor rural não contribuinte, valor de referência e redutores dos imóveis, receita da pessoa física locadora, UPF, patrimônio líquido da comercial exportadora). Valores mensais divulgados até o último dia útil de cada mês nos sites do CGIBS e da Receita. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 14, de 14/12/2026","Fatores de redução e margens presumidas na importação de serviços financeiros remunerados por margem, a partir de 01/01/2027 (ex.: crédito e títulos, redução de 85%). Assunto específico do regime de serviços financeiros","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 15, de 14/12/2026","Prazos transitórios de pagamento da CBS e do IBS de janeiro a outubro de 2027, com recolhimento do saldo estimado até o último dia útil do mês seguinte. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Conjunto RFB/CGIBS nº 16, de 15/12/2026","Documentos que justificam o retorno ao País de bens exportados sem incidência de CBS e IBS; prazo de 360 dias (720 para pedras preciosas e joias) para o retorno de bens exportados em consignação e não vendidos","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 17, de 15/12/2026","Até 30/06/2027, a empresa com drawback suspensão usa a suspensão da CBS e do IBS sem a habilitação dos regulamentos: basta o ato concessório do drawback válido","sem efeito"],
 ["Ato Conjunto RFB/CGIBS nº 18, de 15/12/2026","Venda ou transferência de bens do Reporto antes de 5 anos: exige recolher a CBS e o IBS suspensos, com multa e juros, e autorização da Receita e do CGIBS","sem efeito"],
 ["Instrução Normativa RFB nº 2.356, de 15/12/2026","Nova norma das retenções na fonte de IR e CSLL a partir de 01/01/2027 (pagamentos entre empresas e por órgãos públicos); revoga, entre outras, as IN SRF 459/2004 e RFB 1.234/2012. Ver aba Prazos e obrigações","aplicada"],
 ["Ato Declaratório Interpretativo RFB nº 10, de 15/12/2026","Empresa do Simples Nacional que optar por recolher a CBS pelo regime regular tem direito ao crédito presumido do estoque (LC 214, art. 381; regulamento da CBS, arts. 605 a 613). Ver aba Crédito do estoque","aplicada"],
 ["Instrução Normativa RFB nº 2.355, de 04/12/2026","Créditos de PIS/Cofins não cumulativos que sobrarem em 31/12/2026 podem ser usados para pagar a CBS, por pedido (PUC) no PER/DCOMP depois da EFD-Contribuições de dezembro/2026 (LC 214, art. 378). Ver aba Crédito do estoque","aplicada"],
 ["Portaria Conjunta MF/CGIBS nº 14, de 02/10/2026","Metodologia de cálculo das alíquotas específicas (por litro, kg etc.) de IBS e CBS dos combustíveis do regime monofásico: CBS a partir de 2027, IBS a partir de 2029; divulgação até 30 de setembro de cada ano","aplicada"],
 ["Ato Técnico Conjunto RFB/CGIBS nº 15, de 09/12/2026 (publicado em 11/12/2026)","Aprova a Nota Técnica SE/CGNFS-e nº 008, versão 1.03 (documento auxiliar da NFS-e, DANFSe). Ver aba Prazos e obrigações","sem efeito"],
 ["Notícia oficial do CGIBS, 12/11/2026 (4ª Reunião Ordinária)","Aprovou a versão 2 do regulamento (publicada depois como Resolução CGIBS nº 23/2026), a prorrogação da DeRE e a dispensa temporária de CNPJ para produtor rural e transportador autônomo","aplicada"],
 ["Comunicado RFB/SPED, 05/11/2026: EFD-Contribuições, Nota Técnica nº 13/2026","Como a EFD-Contribuições fica a partir de 2027 (saldos credores, créditos presumidos de depreciação e do estoque, regime de caixa). Ver aba Prazos e obrigações","aplicada"],
 ["Notícia RFB, 09/11/2026: novas APIs de apuração da CBS","Consulta de débitos e créditos de CBS por API (testes e produção beta). Ver aba Prazos e obrigações","aplicada"],
 ["Cartilha da Receita Federal: Cashback, imposto de volta para as famílias (atualizada em 02/12/2026)","Quem tem direito, percentuais (100% da CBS em energia, água, esgoto, gás canalizado, telecomunicações e botijão de até 13 kg; 20% nos demais), CPF na nota, calendário (CBS desde jan/2027, IBS desde jan/2029). Disponível no chat","aplicada"],
 ["Cartilha da Receita Federal: O que muda para medicamentos e saúde menstrual (dez/2026)","Alíquota zero (arts. 146 e 147) e redução de 60% (art. 133), lista de medicamentos a cada 120 dias e condição CMED. Disponível no chat e nas fichas","aplicada"],
 ["Cartilha da Receita Federal: Locação de imóveis, o que muda com o IBS e a CBS (dez/2026)","Quando a pessoa física é contribuinte, redução de 70%, redutor social, temporada como hotelaria, opção de 3,65% para contratos antigos, CNPJ e nota fiscal. Disponível no chat e na ficha de locação","aplicada"],
 ["Resolução CGIBS nº 14, de 29/07/2026","Percentual da arrecadação do IBS que financia o Comitê Gestor em 2027","sem efeito"],
 ["Resoluções CGIBS nº 1, 2, 3, 4, 5, 8, 9, 11, 16, 17, 18, 19, 20, 21 e 24 de 2026","Funcionamento interno do Comitê Gestor: comissões, eleição, regimento, estrutura, processo eletrônico, licitações e contratações, competências, pessoal, tipos de atos e Comissão de Ética","sem efeito"],
 ["Portarias CGIBS nº 1 a 14 de 2026 e Portarias CGIBS/DIREX nº 5 a 8 de 2026","Funcionamento interno do Comitê Gestor: eleições e posses, servidores cedidos, orçamento, contador, aplicações financeiras, representantes no Comitê de Harmonização, sistema de gestão fiscal (SIGEF) e comissões de contratação","sem efeito"],
 ["Comunicado Conjunto CGIBS/RFB nº 01/2025, de 02/12/2025","Orientações para o ano de teste de 2026 (documentos fiscais com CBS e IBS destacados); depois detalhadas pelos Atos Conjuntos RFB/CGIBS nº 1/2025, 4/2026 e 5/2026","sem efeito"],
 ["Cartilhas CGIBS: Apuração do IBS, volumes 1 (2025) e 2 (jan/2026)","Como os documentos fiscais eletrônicos alimentam a apuração assistida do IBS. Disponíveis no chat","aplicada"],
 ["Guia CGIBS: impactos administrativos da reforma tributária (edição 3.0, 19/06/2026)","Orientações aos Estados e Municípios sobre a gestão do IBS (não trata de benefícios)","sem efeito"],
 ["Notícia RFB/CGIBS, 04/12/2026: prazo de opção das cooperativas prorrogado","Por decisão judicial, a opção das cooperativas pelo regime específico do IBS e da CBS para 2027 vai até 15/12/2026. Ver aba Prazos e obrigações e ficha de cooperativas","aplicada"],
 ["Notícias CGIBS de 03/12 e 10/12/2026 (DeRE)","Produção (beta) da DeRE recebe os eventos mensais desde 04/12/2026; códigos de tributação da versão 1.4.0 aceitos desde 10/12/2026, junto com os da 1.3.0. Ver aba Prazos e obrigações","aplicada"],
 ["Resoluções CGIBS nº 7, 10, 12, 15 e 22 de 2026","Orçamento do Comitê Gestor para 2026 e 2027 e alterações orçamentárias","sem efeito"],
 ["Tabela NCM vigente em 30/10/2026 (última atualização: Resolução Gecex nº 926/2026)","Códigos e descrições oficiais de todas as mercadorias","base"],
 ["NBS 2.0 (Anexo I da Portaria Conjunta RFB/SCS, com alterações até 06/12/2018)","Códigos e descrições oficiais dos serviços","base"],
 ["CNAE-Subclasses 2.3 (IBGE)","Atividades econômicas, ligadas às regras que podem se aplicar a cada uma","base"],
 ["TIPI 2022 (Decreto nº 11.158/2022, atualizada até o ADE RFB nº 1/2026)","Não é mais mostrada: a partir de 2027 o IPI tem alíquota zero, exceto produtos com industrialização incentivada na Zona Franca de Manaus (ADCT, art. 126, III, \"a\"). Serve de referência para as alíquotas iniciais do Imposto Seletivo (MP nº 1.399/2026, art. 3º, § 1º, III)","base"],
]
# ---- Imposto Seletivo em 2027: alíquotas da MP nº 1.399/2026 (efeitos a partir de 02/02/2027) ----
# item = item do Anexo XVII da LC 214; p = códigos (prefixos); x = exceções; t = texto mostrado
IS_MP=[
 {"item":"1","p":["87.03"],"x":[],"t":"Automóveis (87.03): 6,3% mais os ajustes de sustentabilidade do Anexo II da MP, multiplicado pelo fator de conversão 1,21 (MP 1.399/2026, Anexos I, II e V)"},
 {"item":"1","p":["8704.21","8704.31","8704.41.00","8704.51.00","8704.60.00","8704.90.00"],"x":[],"t":"Veículos de carga leves: 3,9% mais os ajustes do Anexo III da MP, multiplicado pelo fator 1,21 (Anexos I, III e V). Caminhões (peso bruto total de 3.500 kg ou mais) não pagam (art. 5º, I)"},
 {"item":"2","p":["88.02"],"x":["8802.60.00"],"t":"Aeronaves: 6,8% (MP 1.399/2026, Anexo V)"},
 {"item":"2","p":["8903.3"],"x":[],"t":"Barcos a motor (8903.3): 12,0% (Anexo V)"},
 {"item":"2","p":["89.03"],"x":["8903.3"],"t":"Demais embarcações de recreio ou de esporte, a motor: 7,8% (Anexo V)"},
 {"item":"3","p":["2402.20.00","2402.10.00"],"x":[],"t":"Cigarros (2402.20.00, exceto o Ex 01) e cigarrilhas do Ex 01 do 2402.10.00: 66,7% mais R$ 3,50 de alíquota específica (Anexo IV)"},
 {"item":"3","p":["24.01","24.02","24.03","24.04"],"x":[],"t":"Demais produtos fumígenos: 37,5% (Anexo IV)"},
 {"item":"4","p":["22.03"],"x":[],"t":"Cervejas de malte: 4,2% (Anexo IV)"},
 {"item":"4","p":["22.04","22.06"],"x":["2204.21.00","2204.22.11","2204.22.19","2204.29.10"],"t":"Vinhos (22.04) e bebidas da 22.06: 8,0%; na 2206.00.90, só se o teor alcoólico for de até 14% (Anexo IV)"},
 {"item":"4","p":["22.05"],"x":[],"t":"Vermutes e demais bebidas da 22.05: 12,0% (Anexo IV)"},
 {"item":"4","p":["2204.21.00","2204.22.11","2204.22.19","2204.29.10"],"x":[],"t":"Vinhos da Madeira, do Porto e de Xerez: 16,0% (Anexo IV)"},
 {"item":"4","p":["2206.00.90"],"x":[],"t":"Bebidas da 2206.00.90 com teor alcoólico acima de 14%: 16,0% (Anexo IV)"},
 {"item":"4","p":["2208.90.00"],"x":[],"t":"Bebidas refrescantes com teor alcoólico abaixo de 8% (2208.90.00): 16,0% (Anexo IV)"},
 {"item":"4","p":["2208.40.00"],"x":[],"t":"Aguardente de cana-de-açúcar (exceto as obtidas do melaço): 20,0% (Anexo IV)"},
 {"item":"4","p":["22.08"],"x":[],"t":"Demais bebidas da 22.08, inclusive rum e aguardentes obtidas do melaço: 24,0% (Anexo IV)"},
 {"item":"4","p":["22.03","22.04","22.05","22.06","22.08"],"x":[],"t":"Pequenos produtores (até 250 mil litros de álcool por ano): redução de 10% a 40% da alíquota (art. 6º, IV, e Anexo VI)"},
 {"item":"5","p":["2202.10.00"],"x":[],"t":"Bebidas açucaradas (2202.10.00): 2,6% (MP 1.399/2026, Anexo IV)"},
 {"item":"6","p":["26.01","2709.00.10","2711.11.00","2711.21.00"],"x":[],"t":"Bens minerais extraídos: alíquota zero até 31/12/2027 (art. 6º, III, \"a\", 3)"},
]
IS_GERAL="Imposto Seletivo em 2027: alíquotas da Medida Provisória nº 1.399/2026, com efeitos a partir de 02/02/2027. Na importação, as alíquotas de bebidas são multiplicadas por 1,45 e as de veículos, aeronaves e embarcações por 1,17 (art. 8º). IBS e CBS continuam incidindo normalmente."
SINON={"refrigerante":["2202.10.00"],"refrigerantes":["2202.10.00"]}
NCM=json.load(open("ncm.json"))
# ---- identificadores das atividades (usados pelo mapa CNAE) ----
IDS={"innatura":"Produtos agropecuários","rural":"Compra de produtor rural","med60":"Medicamentos registrados","med0":"Medicamentos de alíquota zero",
 "comunic":"Comunicação institucional","desporto":"Atividades desportivas","ict":"Serviços de pesquisa e desenvolvimento de ICT","transpurb":"Transporte público coletivo urbano",
 "reabil":"Reabilitação urbana","imoveis":"Bens imóveis: venda","locacao":"Bens imóveis: locação","bares":"Bares, restaurantes","hotel":"Hotelaria",
 "transpinter":"Transporte coletivo intermunicipal","turismo":"Agências de turismo","coop":"Sociedades cooperativas","financ":"Serviços financeiros","planos":"Planos de assistência",
 "apostas":"Concursos de prognósticos","combust":"Combustíveis","saf":"Sociedade Anônima do Futebol","residuos":"Compra de resíduos","usados":"Compra de bens móveis usados",
 "imunes":"Imunidades"}
for k_,p_ in {"adv":"advogados","cont":"contabilistas","arq":"arquitetos","adm":"administradores","eng":"engenheiros","vet":"médicos veterinários","edf":"profissionais de educação física"}.items(): IDS["prof-"+k_]="Serviços de "+p_
for a_ in A:
    for k_,t_ in IDS.items():
        if a_["t"].startswith(t_): a_["id"]=k_
# avisos de atualização (datas e obrigações; não mudam alíquota nem redução)
AVISO={
 "rural":"Produtor rural pessoa física que não optar pelo regime regular fica dispensado de inscrição no CNPJ de 1º/01/2027 a 31/12/2028 e segue identificado pelo CPF (Ato Conjunto RFB/CGIBS nº 8, de 13/11/2026, art. 2º).",
 "financ":"Regulamento do IBS alterado pela Resolução CGIBS nº 23/2026 (02/12/2026), com várias mudanças no setor financeiro (arts. 269 a 334, inclusive os novos arts. 312-A, 312-B, 315-A a 315-D e 327-A a 327-D). DeRE: entregas de 15/12/2026 (fase 2) e 1º/01/2027 (fase 3), conforme o Ato Conjunto RFB/CGIBS nº 7/2026. Ver aba Prazos e obrigações.",
 "planos":"DeRE (declaração de regimes específicos): evento D-3201 a partir de 1º/01/2027 (Ato Conjunto RFB/CGIBS nº 7/2026). Ver aba Prazos e obrigações.",
 "apostas":"DeRE (declaração de regimes específicos): evento D-4201 a partir de 1º/01/2027 (Ato Conjunto RFB/CGIBS nº 7/2026). Ver aba Prazos e obrigações.",
}
for a_ in A:
    if a_["t"].startswith("Frete de transportador autônomo"): a_["aviso"]="Transportador autônomo de cargas que não optar pelo regime regular fica dispensado de inscrição no CNPJ de 1º/01/2027 a 31/12/2028 e segue identificado pelo CPF (Ato Conjunto RFB/CGIBS nº 8, de 13/11/2026, art. 2º)."
_ids={a_.get("id") for a_ in A}
assert all(k_ in _ids for k_ in IDS)
# Decreto nº 13.194/2026 (altera o regulamento da CBS, Decreto nº 12.955/2026)
D13194={
 "imoveis":"Ato Conjunto RFB/CGIBS nº 11/2026: imóvel sem valor de referência no Sinter em 31/12/2026 pode ter o redutor de ajuste fixado pelo valor de mercado estimado (laudo, valor venal de IPTU/ITBI/ITCMD/ITR ou vendas equivalentes), informado na primeira venda a partir de 2027 na NF-e ABI; o Fisco pode rever se passar 20% do valor de referência. Ver aba Prazos e obrigações. Regulamento da CBS (Decreto nº 13.194/2026): define serviço de construção civil (art. 360, §§ 13 a 15), administração de imóvel (§ 12-A) e permuta com torna (§ 4º); caução não sofre CBS até ser revertida (art. 363, §§ 6º e 7º); regras do redutor de ajuste estimado e recálculo (arts. 375 e 375-A). Ver aba Regulamento CBS.",
 "locacao":"Regulamento da CBS (Decreto nº 13.194/2026): administração de imóvel inclui gestão predial, de condomínio e de locações (art. 360, § 12-A). Ver aba Regulamento CBS.",
 "coop":"Prazo de opção para 2027 prorrogado para 15/12/2026, por decisão judicial: opção e lista de associados pelo Portal de Serviços da Receita Federal (RFB e CGIBS, notícia de 04/12/2026). Regulamento da CBS (Decreto nº 13.194/2026): a opção pelo regime é feita de 1º de setembro a 30 de novembro do ano anterior (art. 393, § 1º); não há anulação de crédito quando a operação tem alíquota zero por outro dispositivo (art. 391, § 4º).",
 "rural":"Regulamento da CBS (Decreto nº 13.194/2026): também é produtor rural quem faz aquicultura ou pesca, e o produtor integrado ganhou definição própria (art. 238, II e III).",
 "combust":"Portaria Conjunta MF/CGIBS nº 14/2026: metodologia de cálculo das alíquotas específicas por unidade de medida (CBS a partir de 2027 e IBS a partir de 2029), com base na carga de PIS/Cofins e ICMS de julho de 2025 a junho de 2026; divulgação até 30 de setembro de cada ano.",
 "financ":"Regulamento da CBS (Decreto nº 13.194/2026): muitas regras do setor mudaram (créditos de quem toma crédito, antecipação de recebíveis, fidelização, seguros, consórcio, novo regime para proteção patrimonial mutualista). Ver aba Regulamento CBS.",
}
# Cartilhas da Receita Federal (dez/2026): orientação, sem mudança de alíquota
CARTILHA={
 "locacao":"Cartilha da Receita Federal (dez/2026): a pessoa física só é contribuinte se, no ano anterior, alugou mais de 3 imóveis distintos E teve receita de locação acima do limite (R$ 240 mil corrigidos pelo IPCA; cerca de R$ 260,5 mil até out/2026), conforme LC 214/2025, art. 251, § 1º, I; empresa no regime regular entra no regime imobiliário mesmo com um só imóvel; aluguel residencial por temporada (até 90 dias) segue as regras de hotelaria (art. 253); contratos por prazo determinado firmados até 16/01/2025 podem optar por 3,65% sobre a receita (art. 487).",
 "med0":"Cartilha da Receita Federal (dez/2026): a lista de medicamentos com alíquota zero é divulgada a cada 120 dias pelo Ministério da Fazenda e pelo Comitê Gestor, ouvido o Ministério da Saúde (art. 146, §§ 3º e 4º).",
 "med60":"Cartilha da Receita Federal (dez/2026): a redução de 60% é sobre a alíquota, não sobre o preço; para medicamento industrializado ou importado, só vale se a empresa firmou compromisso de ajustamento de conduta com a União e o Comitê Gestor ou cumpre as regras da CMED (art. 133, § 2º).",
}
FONTES["art223"]["aviso"]="Cartilha da Receita Federal (dez/2026): a alíquota zero está ligada ao produto (NCM 9619.00.00 e normas da Anvisa), sem cadastro, renda ou idade de quem compra; não se confunde com a distribuição gratuita do Programa Dignidade Menstrual."
for a_ in A:
    if a_.get("id") in CARTILHA: a_["aviso"]=(a_.get("aviso","")+" "+CARTILHA[a_["id"]]).strip()
for a_ in A:
    if a_.get("id") in AVISO: a_["aviso"]=AVISO[a_["id"]]
    if a_.get("id") in D13194: a_["aviso"]=(a_.get("aviso","")+" "+D13194[a_["id"]]).strip()
assert all(v_[2:] in _ids for vs_ in CNAE_MAP.values() for v_ in vs_ if v_.startswith("a:")) if "CNAE_MAP" in dir() else True
assert all(k_ in _ids for k_ in IDS), [k_ for k_ in IDS if not any(a_.get("id")==k_ for a_ in A)]

# ---- CNAE -> regras que podem se aplicar (por afinidade; a lei não traz tabela CNAE) ----
# chave = dígitos do início do código CNAE (divisão, grupo, classe ou subclasse); valor = atividades (a:) ou anexos (x:)
CNAE_MAP={
 "01":["a:innatura","a:rural"],"02":["a:innatura","a:rural"],"03":["a:innatura","a:rural"],
 "2013":["x:IX"],"2051":["x:IX"],"1111":["x:XVII"],"1112":["x:XVII"],"1113502":["x:XVII"],"1122401":["x:XVII"],"1220401":["x:XVII"],"1220402":["x:XVII"],"1220499":["x:XVII"],"2910701":["x:XVII"],"3012":["x:XVII"],"3041":["x:XVII"],"4683":["x:IX"],"0161":["x:IX"],"0162":["x:IX"],
 "85":["x:II"],"86":["x:III"],"87":["x:III"],"88":["x:III"],
 "6911":["a:prof-adv"],"6920":["a:prof-cont"],"7111":["a:prof-arq"],"7112":["a:prof-eng"],
 "7020":["a:prof-adm"],"7500":["a:prof-vet"],"9313":["a:prof-edf","a:desporto"],
 "7210":["a:ict"],"7220":["a:ict"],
 "5611":["a:bares"],"10911":["a:bares"],"47211":["a:bares"],
 "551":["a:hotel"],"559":["a:hotel"],"9321":["a:hotel"],
 "4921":["a:transpurb"],"4912402":["a:transpurb"],"4912403":["a:transpurb"],"4912401":["a:transpinter"],
 "4922":["a:transpinter"],"4929":["a:transpinter"],"5091":["a:transpinter"],"5099":["a:transpinter"],"5111":["a:transpinter"],"5120":["a:transpinter"],
 "7911":["a:turismo"],"7912":["a:turismo"],"7990":["a:turismo"],
 "64":["a:financ"],"65":["a:financ"],"66":["a:financ"],"6550":["a:planos"],"9200":["a:apostas"],
 "41":["a:imoveis","a:reabil"],"42":["a:imoveis"],"43":["a:imoveis"],"6810201":["a:imoveis"],"6810202":["a:locacao"],"6810203":["a:imoveis"],"682":["a:imoveis"],
 "1921":["a:combust"],"1922":["a:combust"],"1931":["a:combust"],"1932":["a:combust"],"4681":["a:combust"],"4731":["a:combust"],
 "931":["a:desporto"],"9001":["x:X"],"9002":["x:X"],"9003":["x:X"],"591":["x:X"],"8230":["x:X"],"6391":["x:X"],"9102":["x:X"],
 "7311":["a:comunic"],"7312":["a:comunic"],"7319":["a:comunic"],"7320":["a:comunic"],
 "381":["a:residuos"],"383":["a:residuos"],"4687":["a:residuos"],"4511102":["a:usados"],"4511104":["a:usados"],
 "4771":["a:med60","a:med0"],"2121":["a:med60","a:med0"],"2123":["a:med60","a:med0"],"4644":["a:med60","a:med0"],
 "9491":["a:imunes"],"9492":["a:imunes"],
}
assert all(v_[2:] in _ids for vs_ in CNAE_MAP.values() for v_ in vs_ if v_.startswith("a:")), "CNAE_MAP com id inexistente"
# ---- NBS -> regras por atividade (a redução de 30% e os regimes específicos não têm lista de NBS na lei) ----
NBS_MAP={"101":["a:imoveis"],"10301":["a:bares"],"103013":["!a:bares"],  # 1.0301.3x: alimentação sob contrato, fora do regime (art. 397, I)
 "10303":["a:hotel"],"10304":["a:hotel"],"10401":["a:transpurb"],"10402":["a:transpinter"],
 "109":["a:financ"],"10910":["a:planos"],"11001":["a:imoveis"],"11002":["a:locacao"],"11201":["a:ict"],
 "11301":["a:prof-adv"],"11302":["a:prof-cont"],"11303":["a:prof-cont","a:prof-adv"],"11401":["a:prof-adm"],"11402":["a:prof-arq"],"11403":["a:prof-eng"],"11405":["a:prof-vet"],
 "11406":["a:comunic"],"11805":["a:turismo"],"122051200":["a:desporto"],"12505":["a:desporto","a:prof-edf"],"12507":["a:hotel"]}
assert all(v_.lstrip("!")[2:] in _ids for vs_ in NBS_MAP.values() for v_ in vs_), "NBS_MAP com id inexistente"
NBS=json.load(open("nbs.json")); CNAE=json.load(open("cnae.json"))
SIMPLES=json.load(open("simples.json"))
json.dump({"fontes":FONTES,"itens":itens,"ativ":A,"normas":NORMAS,"lc381":LC381,"lc383":LC383,"ncm":NCM,"nbs":NBS,"cnae":CNAE,"cnaemap":CNAE_MAP,"nbsmap":NBS_MAP,"ismp":IS_MP,"simples":SIMPLES,"isgeral":IS_GERAL,"sinon":SINON,"chat":(json.load(open("../chat.json")) if __import__("os").path.exists("../chat.json") else {})}, open("data.json","w"), ensure_ascii=False, separators=(",",":"))
from collections import Counter
print(len(itens), Counter(i["a"] for i in itens)); print(len(A))
print([ (i["n"],i["p"],i["x"]) for i in itens if i["a"]=="I"][18:20])
print(sum(1 for i in itens if not i["p"] and not i["pend"]), [ (i["a"],i["n"],i["d"][:60]) for i in itens if not i["p"]][:15])
