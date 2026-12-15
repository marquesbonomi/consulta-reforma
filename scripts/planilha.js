// Leitura e gravação de planilhas no navegador, sem bibliotecas externas (o arquivo do cliente não sai do computador).
// Lê .xlsx (zip + XML) e .csv; grava .xlsx simples (uma aba, texto e porcentagem).
// Usado pela aba "Pergunte sobre a reforma" (inserido na página pelo montar.sh) e pelos testes (scripts/planilha.test.mjs).
const PLAN = (() => {
  // ---------- zip ----------
  const u16 = (b, o) => b[o] | (b[o + 1] << 8);
  const u32 = (b, o) => (b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)) >>> 0;
  async function inflar(dados) {
    const ds = new DecompressionStream("deflate-raw");
    const buf = await new Response(new Blob([dados]).stream().pipeThrough(ds)).arrayBuffer();
    return new Uint8Array(buf);
  }
  async function lerZip(bytes) {
    const b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
    let e = b.length - 22; while (e >= 0 && u32(b, e) !== 0x06054b50) e--;
    if (e < 0) throw new Error("Arquivo não é uma planilha .xlsx válida.");
    const n = u16(b, e + 10); let p = u32(b, e + 16); const arqs = {};
    for (let i = 0; i < n; i++) {
      if (u32(b, p) !== 0x02014b50) break;
      const met = u16(b, p + 10), tam = u32(b, p + 20), ln = u16(b, p + 28), le = u16(b, p + 30), lc = u16(b, p + 32), off = u32(b, p + 42);
      const nome = new TextDecoder().decode(b.subarray(p + 46, p + 46 + ln));
      const ini = off + 30 + u16(b, off + 26) + u16(b, off + 28), dados = b.subarray(ini, ini + tam);
      arqs[nome] = { met, dados };
      p += 46 + ln + le + lc;
    }
    return {
      nomes: Object.keys(arqs),
      async texto(nome) { const a = arqs[nome]; if (!a) return null; const d = a.met === 0 ? a.dados : await inflar(a.dados); return new TextDecoder().decode(d); },
    };
  }
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = (b) => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  function gravarZip(arquivos) { // [{nome, texto}] sem compressão
    const enc = new TextEncoder(), partes = [], central = []; let off = 0;
    const le = (n, t) => { const a = new Uint8Array(t); for (let i = 0; i < t; i++) a[i] = (n >>> (8 * i)) & 0xff; return a; };
    for (const f of arquivos) {
      const nome = enc.encode(f.nome), d = enc.encode(f.texto), c = crc32(d);
      const cab = [le(0x04034b50, 4), le(20, 2), le(0, 2), le(0, 2), le(0, 2), le(0x21, 2), le(c, 4), le(d.length, 4), le(d.length, 4), le(nome.length, 2), le(0, 2), nome];
      central.push([le(0x02014b50, 4), le(20, 2), le(20, 2), le(0, 2), le(0, 2), le(0, 2), le(0x21, 2), le(c, 4), le(d.length, 4), le(d.length, 4), le(nome.length, 2), le(0, 2), le(0, 2), le(0, 2), le(0, 2), le(0, 4), le(off, 4), nome]);
      for (const x of cab) { partes.push(x); off += x.length; }
      partes.push(d); off += d.length;
    }
    let tc = 0; for (const c of central) for (const x of c) { partes.push(x); tc += x.length; }
    partes.push(le(0x06054b50, 4), le(0, 2), le(0, 2), le(arquivos.length, 2), le(arquivos.length, 2), le(tc, 4), le(off, 4), le(0, 2));
    return new Blob(partes, { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  }
  // ---------- xlsx: leitura ----------
  const desesc = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n)).replace(/&#x([0-9a-f]+);/gi, (m, n) => String.fromCharCode(parseInt(n, 16))).replace(/&amp;/g, "&");
  const textoT = (xml) => desesc([...xml.matchAll(/<(?:\w+:)?t(?:\s[^>]*)?>([\s\S]*?)<\/(?:\w+:)?t>/g)].map((m) => m[1]).join(""));
  const colIdx = (ref) => { const l = ref.replace(/\d+/g, ""); let n = 0; for (const ch of l) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  async function lerXlsx(bytes) {
    const z = await lerZip(bytes);
    const wb = (await z.texto("xl/workbook.xml")) || "";
    const rels = (await z.texto("xl/_rels/workbook.xml.rels")) || "";
    const prim = wb.match(/<(?:\w+:)?sheet\b[^>]*>/);
    let alvo = "xl/worksheets/sheet1.xml";
    if (prim) {
      const rid = (prim[0].match(/r:id="([^"]+)"/) || [])[1];
      const rel = rid && rels.match(new RegExp(`<Relationship\\b[^>]*Id="${rid}"[^>]*>`));
      const t = rel && (rel[0].match(/Target="([^"]+)"/) || [])[1];
      if (t) alvo = t.startsWith("/") ? t.slice(1) : "xl/" + t.replace(/^\.\//, "");
    }
    const ss = ((await z.texto("xl/sharedStrings.xml")) || "").match(/<(?:\w+:)?si\b[\s\S]*?<\/(?:\w+:)?si>/g)?.map(textoT) || [];
    const sh = await z.texto(alvo);
    if (!sh) throw new Error("Não encontrei a primeira aba da planilha.");
    const linhas = [];
    for (const rm of sh.matchAll(/<(?:\w+:)?row\b([^>]*)>([\s\S]*?)<\/(?:\w+:)?row>/g)) {
      const rn = +((rm[1].match(/\br="(\d+)"/) || [])[1] || linhas.length + 1) - 1, lin = [];
      let ci = 0;
      for (const cm of rm[2].matchAll(/<(?:\w+:)?c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/(?:\w+:)?c>)/g)) {
        const at = cm[1], corpo = cm[2] || "", ref = (at.match(/\br="([A-Z]+\d+)"/) || [])[1];
        if (ref) ci = colIdx(ref);
        const t = (at.match(/\bt="(\w+)"/) || [])[1], v = (corpo.match(/<(?:\w+:)?v>([\s\S]*?)<\/(?:\w+:)?v>/) || [])[1];
        lin[ci] = t === "s" ? ss[+v] ?? "" : t === "inlineStr" ? textoT(corpo) : v != null ? desesc(v) : "";
        ci++;
      }
      linhas[rn] = Array.from(lin, (x) => x ?? "");
    }
    return Array.from(linhas, (x) => x || []);
  }
  // ---------- csv ----------
  function lerCsv(texto) {
    texto = texto.replace(/^﻿/, "");
    const prim = texto.split(/\r?\n/)[0] || "", sep = (prim.match(/;/g) || []).length >= (prim.match(/,/g) || []).length && prim.includes(";") ? ";" : prim.includes("\t") ? "\t" : ",";
    const out = []; let lin = [], cel = "", asp = false;
    for (let i = 0; i < texto.length; i++) {
      const ch = texto[i];
      if (asp) { if (ch === '"') { if (texto[i + 1] === '"') { cel += '"'; i++; } else asp = false; } else cel += ch; }
      else if (ch === '"') asp = true;
      else if (ch === sep) { lin.push(cel); cel = ""; }
      else if (ch === "\n" || ch === "\r") { if (ch === "\r" && texto[i + 1] === "\n") i++; lin.push(cel); out.push(lin); lin = []; cel = ""; }
      else cel += ch;
    }
    if (cel !== "" || lin.length) { lin.push(cel); out.push(lin); }
    return out;
  }
  async function lerArquivo(nome, bytes) {
    const n = nome.toLowerCase();
    if (n.endsWith(".xlsx") || n.endsWith(".xlsm")) return lerXlsx(bytes);
    if (n.endsWith(".csv") || n.endsWith(".txt")) { let t = new TextDecoder("utf-8", { fatal: false }).decode(bytes); if (t.includes("�")) t = new TextDecoder("windows-1252").decode(bytes); return lerCsv(t); }
    throw new Error("Use uma planilha .xlsx ou .csv. Arquivos .xls antigos: abra no Excel e salve como .xlsx.");
  }
  // ---------- NCM na planilha ----------
  const digNcm = (v) => { let t = String(v ?? "").trim(); if (/^\d+\.0+$/.test(t)) t = t.replace(/\.0+$/, ""); let d = t.replace(/\D/g, ""); if (d.length === 7) d = "0" + d; return d; };
  function acharColunaNcm(linhas) {
    const cab = linhas.findIndex((l) => l.some((c) => /\bncm\b/i.test(String(c))));
    if (cab >= 0 && cab < 10) { const col = linhas[cab].findIndex((c) => /\bncm\b/i.test(String(c))); return { cab, col }; }
    let melhor = { cab: -1, col: 0, n: 0 }; const larg = Math.max(0, ...linhas.slice(0, 200).map((l) => l.length));
    for (let c = 0; c < larg; c++) { const n = linhas.slice(0, 200).filter((l) => /^\d{8}$/.test(digNcm(l[c])) || /^\d{4}\.?\d{2}\.?\d{2}$/.test(String(l[c] ?? "").trim())).length; if (n > melhor.n) melhor = { cab: -1, col: c, n }; }
    if (!melhor.n) return null;
    const primeira = linhas.findIndex((l) => /^\d{8}$/.test(digNcm(l[melhor.col])));
    return { cab: primeira > 0 ? primeira - 1 : -1, col: melhor.col };
  }
  // ---------- xlsx: gravação ----------
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "");
  const colNome = (i) => { let s = ""; i++; while (i) { const r = (i - 1) % 26; s = String.fromCharCode(65 + r) + s; i = Math.floor((i - 1) / 26); } return s; };
  // linhas: arrays de células; célula = texto, número, ou {pct: fração} (porcentagem) ; cabecalho: índice da linha em negrito
  function gravarXlsx(linhas, { aba = "Planilha", cabecalho = 0, larguras = [] } = {}) {
    const rows = linhas.map((l, r) => `<row r="${r + 1}">` + l.map((v, c) => {
      const ref = colNome(c) + (r + 1), st = r === cabecalho ? ' s="2"' : "";
      if (v && typeof v === "object" && "pct" in v) return `<c r="${ref}" s="1"><v>${v.pct}</v></c>`;
      if (typeof v === "number" && isFinite(v)) return `<c r="${ref}"${st}><v>${v}</v></c>`;
      return v === "" || v == null ? "" : `<c r="${ref}" t="inlineStr"${st}><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
    }).join("") + "</row>").join("");
    const cols = larguras.length ? "<cols>" + larguras.map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("") + "</cols>" : "";
    const ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"', nsr = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
    return gravarZip([
      { nome: "[Content_Types].xml", texto: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>' },
      { nome: "_rels/.rels", texto: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>' },
      { nome: "xl/workbook.xml", texto: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook ${ns} ${nsr}><sheets><sheet name="${esc(aba).slice(0, 31)}" sheetId="1" r:id="rId1"/></sheets></workbook>` },
      { nome: "xl/_rels/workbook.xml.rels", texto: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' },
      { nome: "xl/styles.xml", texto: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet ${ns}><fonts count="2"><font><sz val="10"/><name val="Arial"/></font><font><b/><sz val="10"/><name val="Arial"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf fontId="0"/><xf fontId="0" numFmtId="10" applyNumberFormat="1"/><xf fontId="1" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>` },
      { nome: "xl/worksheets/sheet1.xml", texto: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet ${ns} ${nsr}><sheetViews><sheetView workbookViewId="0"><pane ySplit="${cabecalho + 1}" topLeftCell="A${cabecalho + 2}" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>${cols}<sheetData>${rows}</sheetData></worksheet>` },
    ]);
  }
  return { lerZip, lerXlsx, lerCsv, lerArquivo, digNcm, acharColunaNcm, gravarXlsx, crc32 };
})();
if (typeof module !== "undefined") module.exports = PLAN;
