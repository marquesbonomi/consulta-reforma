# Lê as normas de fontes/legislacao (EC 132, LC 227, portarias) e devolve trechos artigo por artigo para o chat.
# Usado por corpus.py. Artigos são aceitos só em sequência (1, 2, 3...), para não confundir com artigos
# de outras leis citados entre aspas; nas emendas, cada dispositivo alterado vira um trecho próprio.
import re, subprocess, os
NORMAS_LEG = [
    ("ec-132-2023.pdf", "EC 132/2023", True),
    ("lc-227-2026.pdf", "LC 227/2026", False),
    ("lc-238-2026.pdf", "LC 238/2026 (limite do MEI)", False),
    ("decreto-13140-2026.pdf", "Decreto nº 13.140/2026 (dispensas do nanoempreendedor e do MEI)", False),  # texto do Planalto em decreto-13140-2026.txt
    ("adi-rfb-10-2026.pdf", "ADI RFB nº 10/2026 (crédito do estoque no Simples híbrido)", False),  # texto do site de normas da Receita em .txt
    ("in-rfb-2355-2026.pdf", "IN RFB nº 2.355/2026 (créditos de PIS/Cofins usados na CBS)", False),
    ("in-rfb-2356-2026.pdf", "IN RFB nº 2.356/2026 (retenção de IR e CSLL a partir de 2027)", False),
    ("mp-1399-2026.pdf", "MP nº 1.399/2026 (alíquotas do Imposto Seletivo em 2027)", False),  # texto do Planalto em mp-1399-2026.txt  # texto do Planalto em lc-238-2026.txt (cópia da página em .htm)
    ("portaria-conjunta-mf-cgibs-14-2026.pdf", "Portaria Conjunta MF/CGIBS nº 14/2026 (combustíveis)", False),
    ("portaria-conjunta-mf-cgibs-7-2026.pdf", "Portaria Conjunta MF/CGIBS nº 7/2026", False),
    ("portaria-rfb-501-2024.pdf", "Portaria RFB nº 501/2024", False),
    ("portaria-rfb-549-2025.pdf", "Portaria RFB nº 549/2025", False),
    ("../atos/ato-conjunto-rfb-cgibs-1-2025.pdf", "Ato Conjunto RFB/CGIBS nº 1/2025", False),
    ("../atos/ato-conjunto-rfb-cgibs-2-2026.pdf", "Ato Conjunto RFB/CGIBS nº 2/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-3-2026.pdf", "Ato Conjunto RFB/CGIBS nº 3/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-4-2026.pdf", "Ato Conjunto RFB/CGIBS nº 4/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-5-2026.pdf", "Ato Conjunto RFB/CGIBS nº 5/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-6-2026.pdf", "Ato Conjunto RFB/CGIBS nº 6/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-7-2026.pdf", "Ato Conjunto RFB/CGIBS nº 7/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-8-2026.pdf", "Ato Conjunto RFB/CGIBS nº 8/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-9-2026.pdf", "Ato Conjunto RFB/CGIBS nº 9/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-10-2026.pdf", "Ato Conjunto RFB/CGIBS nº 10/2026", False),
    ("../atos/ato-conjunto-rfb-cgibs-11-2026.pdf", "Ato Conjunto RFB/CGIBS nº 11/2026 (valor de mercado do imóvel)", False),
    ("../atos/ato-conjunto-rfb-cgibs-12-2026.pdf", "Ato Conjunto RFB/CGIBS nº 12/2026 (emissão dos documentos fiscais)", False),
    ("../atos/ato-conjunto-rfb-cgibs-13-2026.pdf", "Ato Conjunto RFB/CGIBS nº 13/2026 (atualização de valores pelo IPCA)", False),
    ("../atos/ato-conjunto-rfb-cgibs-14-2026.pdf", "Ato Conjunto RFB/CGIBS nº 14/2026 (importação de serviços financeiros)", False),
    ("../atos/ato-conjunto-rfb-cgibs-15-2026.pdf", "Ato Conjunto RFB/CGIBS nº 15/2026 (prazos de recolhimento em 2027)", False),
    ("../atos/ato-conjunto-rfb-cgibs-16-2026.pdf", "Ato Conjunto RFB/CGIBS nº 16/2026 (retorno de bens exportados)", False),
    ("../atos/ato-conjunto-rfb-cgibs-17-2026.pdf", "Ato Conjunto RFB/CGIBS nº 17/2026 (drawback sem habilitação até 30/06/2027)", False),
    ("../atos/ato-conjunto-rfb-cgibs-18-2026.pdf", "Ato Conjunto RFB/CGIBS nº 18/2026 (transferência de bens do Reporto)", False),  # textos sem PDF: .txt do site de normas da Receita
] + [(f"../atos-tecnicos/ato-tecnico-conjunto-{n}-2026.pdf", f"Ato Técnico Conjunto RFB/CGIBS nº {n}/2026", False) for n in range(1, 16)]
# documentos cujos anexos (listas de membros etc.) não entram no chat
SEM_ANEXOS = {"ato-tecnico-conjunto-9-2026.pdf"}
# artigos que só reescrevem outra lei já incluída na consulta em texto atualizado: entram resumidos
RESUMO = {
    "LC 227/2026, art. 174": "Art. 174. A Lei Complementar nº 214, de 16 de janeiro de 2025, passa a vigorar com as alterações deste artigo. "
        "Observação da consulta: essas alterações já estão no texto atualizado da LC 214/2025 usado nesta consulta; consulte o artigo correspondente da LC 214/2025.",
}
LIXO = re.compile(r"^(.*Auditora?-Fiscal.*|.*Diretor-Executivo do CGIBS|.*Diretor de (Arrecadação|Informações).*|Subsecretári[oa] de .*|Coordenador(a)?-Geral de .*|Atendimento da RFB.*|Creditório da RFB.*|RFB|CGIBS|Amazonas|Joinville/SC|Marabá/PA|\d\d/\d\d/\d{4}, \d\d:\d\d ATO CONJUNTO.*|DIÁRIO OFICIAL DA UNIÃO|Publicado em: .*|Órgão: .*|Este conteúdo não substitui.*|https?://\S+ \d+/\d+|\d+ de \d+|Assinatura digital.*|ROBINSON SAKIYAMA.*|FLAVIO CESAR.*|Secretário Especial da Receita.*|Brasil|Bens e Serviços|Assinado de forma digital|MENDES DE.*|DE OLIVEIRA:\d+|OLIVEIRA:\d+.*|Dados: \d{4}\..*|\d{3} -0\d'00'|\d\d/\d\d/\d{4}, \d\d:\d\d|\d+/\d+|https?://\S+|Lcp 227|Emenda Constitucional nº 132|Port\..*nº \d+-\d{4}|NORMAS|Visão Multivigente|\* Este texto não substitui.*)$")
ART = re.compile(r'^Art\. (\d+)(?:º|°)?(-[A-Z])?\.?\s')
CIT = re.compile(r'^["“]?Art\. (\d+(?:-[A-Z])?)(?:º|°)?\.?\s')

MARCA = re.compile(r'^(Art\. \d|§|Parágrafo|[IVXL]+ ?[-–]|[a-z]\) )')
NOTA = re.compile(r'^\[?(Redação|Incluíd|Revogad|Renumerad)|^dada pel|^pelo\(a\)|date_range|^\[$')

def ler(caminho):
    # PDF só com imagem (escaneado): usa a transcrição .txt de mesmo nome, se houver
    if os.path.exists(caminho[:-4] + ".txt"): txt = open(caminho[:-4] + ".txt", encoding="utf-8").read()
    else: txt = subprocess.run(["pdftotext", caminho, "-"], capture_output=True, text=True, check=True).stdout.replace("\f", "\n")
    ls = [l.strip() for l in txt.split("\n") if l.strip() and not LIXO.match(l.strip())]
    # páginas "multivigentes" da Receita trazem a redação antiga, a marca import_export e a nova: fica só a nova
    # (se logo antes da marca veio a nota de alteração, não há redação antiga a tirar: é dispositivo incluído)
    out, apos_nota = [], False
    for l in ls:
        if l == "import_export":
            if not apos_nota:
                while out and not MARCA.match(out[-1]): out.pop()
                if out: out.pop()
            apos_nota = False
            continue
        if NOTA.search(l):
            antes = re.split(r"\s*\[(Redação|Incluíd|Revogad|Renumerad)", l)[0].strip()
            if antes and not NOTA.search(antes): out.append(antes)
            apos_nota = True; continue
        out.append(l); apos_nota = False
    return out

def juntar(ls):
    t = "\n".join(ls)
    return re.sub(r"(?<![.;:])\n(?!([\"“]?§|[\"“]?[IVXL]+ ?[-–]|[\"“]?[a-z]\)|[\"“]?Parágrafo|[\"“]?Art\.))", " ", t)

def trechos(pasta):
    saida = []
    for arq, nome, emenda in NORMAS_LEG:
        ls = ler(os.path.join(pasta, arq))
        if os.path.basename(arq) in SEM_ANEXOS and "ANEXO I" in ls: ls = ls[:ls.index("ANEXO I")]
        arts, cur, prox = [], None, 1
        for l in ls:
            m = ART.match(l)
            if m and int(m.group(1)) == prox and not m.group(2):
                cur = [m.group(1), []]; arts.append(cur); prox += 1
            if cur: cur[1].append(l)
        for n, linhas in arts:
            rot = f"{nome}, art. {n}{'º' if int(n) < 10 else ''}"
            if rot in RESUMO:
                saida.append((rot, RESUMO[rot])); continue
            if not emenda:
                saida.append((rot, juntar(linhas))); continue
            # emenda: separa cada dispositivo da Constituição/ADCT alterado
            onde = "ADCT" if "Disposições Constitucionais Transitórias" in " ".join(linhas[:3]) else "Constituição"
            blocos, atual, alvo = [], [], None
            for l in linhas:
                c = CIT.match(l)
                if c and l is not linhas[0]:
                    if atual: blocos.append((alvo, atual))
                    atual, alvo = [], c.group(1)
                atual.append(l)
            if atual: blocos.append((alvo, atual))
            for alvo, b in blocos:
                saida.append((rot + (f" (texto do art. {alvo} {"do" if onde == "ADCT" else "da"} {onde})" if alvo else ""), juntar(b)))
    return saida

if __name__ == "__main__":
    import sys
    t = trechos(sys.argv[1])
    for r, x in t: print(len(x), r)
    print(len(t), "trechos")
