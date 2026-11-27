"""
montar_html.py — painel "Índices PLENA, 34 cidades" (passo 2 de 2).

Lê o `dados.json` que o `calcular.py` grava e escreve
`indices_plena_34_cidades.html`: um arquivo só, com o Plotly dentro, que
abre em qualquer navegador sem internet e sem Python. Toda a interação
(trocar índice, peso, destacar cidade, ordenar, baixar CSV) é JavaScript
na própria página.

Rodar depois do calcular.py:  python tools/painel_indices/montar_html.py

Unidade de negócio e Regional de cada cidade vêm do `cidades_unidades.csv`
(mesma pasta). É a divisão da empresa, não a do IBGE.

Cores: o nível do índice em cada ano usa uma rampa azul (um tom só, claro
= baixo, escuro = alto). A VARIAÇÃO entre anos usa verde (subiu) e
laranja (caiu), mais forte quanto maior a mudança -- pedido do Ro, 26/11.
Variação é em pontos da escala de 1 a 5 (não em pontos percentuais: os
índices são médias, não %).
"""
import csv
import json
import unicodedata
from datetime import date
from pathlib import Path

import plotly.offline as po

AQUI = Path(__file__).resolve().parent
j = json.load(open(AQUI / "dados.json", encoding="utf-8"))

NOMES = {
    "IAG": "Avaliação geral da concessionária (P46)",
    "IQPA": "Qualidade percebida da água",
    "ICA": "Confiança na água de torneira",
    "IFA": "Fornecimento de água",
    "IAC": "Avaliação da conta",
    "IACOM": "Avaliação da comunicação",
    "IAA": "Avaliação do atendimento",
    "IMC": "Confiança na concessionária",
    "IMRU": "Relacionamento com o usuário",
    "IMRS": "Responsabilidade social",
    "IM": "Imagem total",
    "ISDE": "Satisfação com o destino do esgoto (P23)",
    "ICCE": "Confiança na coleta de esgoto (IMCE, 2026)",
    "ICTE": "Confiança no tratamento de esgoto (IMCT, 2026)",
}
def uf_bonita(uf):
    if not uf:
        return ""
    t = uf.title()
    for p in (" Do ", " Da ", " De ", " Dos "):
        t = t.replace(p, p.lower())
    return t

def chave_cidade(nome: str) -> str:
    """Sem acento e em maiúscula, a mesma comparação de cidade do calcular.py."""
    return "".join(c for c in unicodedata.normalize("NFKD", nome) if not unicodedata.combining(c)).upper().strip()


def ler_unidades(caminho: Path) -> dict[str, dict[str, str]]:
    """Cidade -> unidade de negócio e regional (divisão da empresa, não as regiões do IBGE).

    A lista separa pedaços de uma cidade ("Cabo Frio - Tamoios"). O painel é por
    município, então vale o nome antes de " - ". Se os pedaços de um município
    caírem em unidades diferentes, não dá pra escolher uma: para com erro.
    """
    mapa: dict[str, dict[str, str]] = {}
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            nome = linha["CIDADE"].split(" - ")[0].strip()
            if not nome:  # linha de total ("ADR - TOTAL"), sem cidade
                continue
            regiao = linha["REGIÃO"].strip().removeprefix("REGIONAL ").title()
            novo = {"un": linha["UNIDADE DE NEGÓCIO"].strip(), "regional": f'{linha["REGIONAL"].strip()} {regiao}'}
            if mapa.setdefault(chave_cidade(nome), novo) != novo:
                raise SystemExit(f"{caminho.name}: '{nome}' aparece com unidade ou regional diferentes.")
    return mapa


for l in j["linhas"]:
    l["uf"] = uf_bonita(l["uf"])

unidades = ler_unidades(AQUI / "cidades_unidades.csv")
cidades_painel = sorted({l["cidade"] for l in j["linhas"] if l["uf"]})  # o Total não tem UF
sem_par = [c for c in cidades_painel if chave_cidade(c) not in unidades]
if sem_par:
    raise SystemExit("Cidades sem linha no cidades_unidades.csv: " + ", ".join(sem_par))

dados = {"linhas": j["linhas"], "historicos": j["indices_historicos"], "so2026": j["indices_2026"],
         "indices": j["indices_historicos"] + j["indices_2026"], "anos": j["anos"], "nomes": NOMES,
         "md5": j["md5"], "iacomImputado": j["iacom_imputado"],
         "geo": {c: unidades[chave_cidade(c)] for c in cidades_painel}, "geradoEm": f"{date.today():%d/%m/%Y}"}

HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Índices PLENA — 34 cidades, 2022 a 2026</title>
<style>
.viz-root {
  color-scheme: light;
  --page: #f9f9f9; --surface-1: #ffffff;
  --text-primary: #191919; --text-secondary: #666666;
  --grid: #e7e7e7; --axis: #c2c2c2; --context: #cfcfcf;
  --border: rgba(11,11,11,0.10);
  --series-1: #257de0; --series-2: #f47230; --series-3: #00b894;
  --accent-wash: rgba(37,125,224,0.10);
  --sobe: #00b894; --cai: #f47230;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) .viz-root {
    color-scheme: dark;
    --page: #0b0b0b; --surface-1: #191919;
    --text-primary: #efefef; --text-secondary: #9c9c9c;
    --grid: #303030; --axis: #474747; --context: #3d3d3d;
    --border: rgba(255,255,255,0.10);
    --series-1: #338ced; --series-2: #e76624; --series-3: #00a888;
    --accent-wash: rgba(51,140,237,0.16);
    --sobe: #00a888; --cai: #e76624;
  }
}
* { box-sizing: border-box; }
body { margin: 0; }
.viz-root { background: var(--page); color: var(--text-primary); min-height: 100vh;
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif; font-size: 14px; line-height: 1.45; }
.wrap { max-width: 1100px; margin: 0 auto; padding: 24px 20px 48px; }
h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
h2 { font-size: 16px; font-weight: 600; margin: 0 0 4px; }
.sub { color: var(--text-secondary); margin: 0 0 16px; }
.filters { display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: flex-end; margin: 0 0 16px; }
.filters label { display: block; font-size: 12px; color: var(--text-secondary); margin-bottom: 4px; }
select, button { font: inherit; color: var(--text-primary); background: var(--surface-1);
  border: 1px solid var(--axis); border-radius: 8px; padding: 6px 10px; }
select { min-width: 220px; }
button { cursor: pointer; }
button:hover, select:hover { border-color: var(--text-secondary); }
button:focus-visible, select:focus-visible, th:focus-visible, tr:focus-visible { outline: 2px solid var(--series-1); outline-offset: 1px; }
.seg { display: inline-flex; border: 1px solid var(--axis); border-radius: 8px; overflow: hidden; }
.seg button { border: 0; border-radius: 0; padding: 6px 12px; }
.seg button + button { border-left: 1px solid var(--axis); }
.seg button[aria-pressed="true"] { background: var(--accent-wash); font-weight: 600; }
.card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin: 0 0 16px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; min-height: 34px; }
.chip { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--axis); border-radius: 999px; padding: 3px 4px 3px 10px; }
.chip .key { width: 16px; height: 3px; border-radius: 2px; display: inline-block; }
.chip button { border: 0; padding: 0 6px; background: transparent; color: var(--text-secondary); }
.hint { color: var(--text-secondary); font-size: 12px; }
.warn { color: var(--text-primary); font-size: 12px; min-height: 18px; }
#grafico { width: 100%; height: 440px; }
.tablewrap { overflow-x: auto; }
table { border-collapse: separate; border-spacing: 2px; width: 100%; font-variant-numeric: tabular-nums; }
th, td { padding: 6px 8px; text-align: right; white-space: nowrap; border-radius: 4px; }
th { font-size: 12px; color: var(--text-secondary); font-weight: 600; cursor: pointer; user-select: none; }
th.txt, td.txt { text-align: left; }
td.geo div { width: max-content; max-width: 150px; white-space: normal; }
th[aria-sort="ascending"]::after { content: " ▲"; font-size: 10px; }
th[aria-sort="descending"]::after { content: " ▼"; font-size: 10px; }
tbody tr { cursor: pointer; }
tbody tr:hover td.txt { background: var(--accent-wash); }
tr.total td { font-weight: 600; }
td.small { font-style: italic; }
td.var { color: var(--text-primary); }
th.var { color: var(--text-secondary); }
tr.grupo td { color: var(--text-secondary); font-size: 12px; font-weight: 600; text-align: left; padding-top: 14px; }
.scale .sw { width: 14px; height: 10px; border-radius: 3px; display: inline-block; }
.mark { display: inline-block; width: 14px; height: 3px; border-radius: 2px; vertical-align: middle; margin-right: 6px; }
.scale { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--text-secondary); margin-top: 10px; flex-wrap: wrap; }
.scale .bar { width: 160px; height: 10px; border-radius: 4px; }
.notes { color: var(--text-secondary); font-size: 13px; }
.notes li { margin: 0 0 6px; }
.notes b { color: var(--text-primary); font-weight: 600; }
.row { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; justify-content: space-between; margin-bottom: 10px; }
</style>
</head>
<body>
<div class="viz-root">
<div class="wrap">
  <h1>Índices da operação PLENA, 2022 a 2026</h1>
  <p class="sub">Média de cada índice (escala de 1 a 5) nas 34 cidades da PLENA que têm entrevistas nos cinco anos. Variação em pontos da escala: verde subiu, laranja caiu.</p>

  <div class="filters" role="group" aria-label="Filtros">
    <div><label for="selIndice">Índice</label><select id="selIndice"></select></div>
    <div><label id="lblPeso">Peso</label>
      <div class="seg" role="group" aria-labelledby="lblPeso">
        <button id="btnCom" aria-pressed="true">Com peso</button><button id="btnSem" aria-pressed="false">Sem peso</button>
      </div></div>
    <div><label for="selCidade">Destacar cidade no gráfico (até 3)</label><select id="selCidade"></select></div>
  </div>

  <div class="card" id="cardGrafico">
    <div class="row">
      <div><h2 id="tituloGrafico"></h2><div class="hint" id="subGrafico"></div></div>
      <div class="chips" id="chips"></div>
    </div>
    <div class="warn" id="aviso" role="status"></div>
    <div id="grafico" role="img"></div>
  </div>

  <div class="card" id="cardTabela">
    <div class="row">
      <div><h2 id="tituloTabela"></h2><div class="hint">Clique numa cidade pra destacar no gráfico. Clique no título de uma coluna pra ordenar.</div></div>
      <div><label id="lblGeo" class="hint">Ao lado da cidade</label><br>
        <div class="seg" role="group" aria-labelledby="lblGeo" id="segGeo">
          <button data-geo="uf" aria-pressed="true">UF</button><button data-geo="un" aria-pressed="false">Unidade</button><button data-geo="regional" aria-pressed="false">Regional</button>
        </div></div>
      <button id="btnCsv">Baixar todos os valores (CSV)</button>
    </div>
    <div class="tablewrap"><table id="tabela"></table></div>
    <div class="scale" id="escala1"></div>
  </div>

  <div class="card" id="cardCidade">
    <div class="row">
      <div><h2>Uma cidade, todos os índices</h2><div class="hint" id="subCidade"></div></div>
      <div><label for="selCidade2" class="hint">Cidade</label><br><select id="selCidade2"></select></div>
    </div>
    <div class="tablewrap"><table id="tabela2"></table></div>
    <div class="scale" id="escala2"></div>
  </div>

  <div class="card notes" id="notas">
    <h2 style="color:var(--text-primary)">Como os números foram feitos</h2>
    <ul id="listaNotas"></ul>
  </div>
</div>
</div>

<script>__PLOTLY__</script>
<script>
const DADOS = __DADOS__;
const TOTAL = "Total das 34 cidades";
const ANOS = DADOS.anos;
const fmt = v => (v == null ? "—" : v.toLocaleString("pt-BR", {minimumFractionDigits: 2, maximumFractionDigits: 2}));
const fmtSinal = v => (v == null ? "—" : Math.abs(v) < 0.005 ? "0,00" : (v > 0 ? "+" : "−") + Math.abs(v).toLocaleString("pt-BR", {minimumFractionDigits: 2, maximumFractionDigits: 2}));
const fmtInt = v => v.toLocaleString("pt-BR");
const MIN_N = 30;

// índice -> cidade -> ano -> {com, sem, n}
const IDX = {};
const UF = {};
for (const l of DADOS.linhas) {
  ((IDX[l.indice] ??= {})[l.cidade] ??= {})[l.ano] = {com: l.com_peso, sem: l.sem_peso, n: l.n};
  UF[l.cidade] = l.uf;
}
const CIDADES = Object.keys(UF).filter(c => c !== TOTAL).sort((a, b) => a.localeCompare(b, "pt-BR"));
// anos que cada índice tem (ICCE/ICTE só 2026), pares de anos seguidos e o período todo
const ANOS_DE = {};
for (const ind of DADOS.indices) ANOS_DE[ind] = ANOS.filter(a => IDX[ind]?.[TOTAL]?.[a]);
const curto = a => a.slice(2);
function pares(anos) {
  const ps = [];
  for (let i = 1; i < anos.length; i++) ps.push({a: anos[i - 1], b: anos[i], t: `${curto(anos[i - 1])}→${curto(anos[i])}`});
  if (anos.length > 2) ps.push({a: anos[0], b: anos[anos.length - 1], t: `Período ${curto(anos[0])}→${curto(anos[anos.length - 1])}`, periodo: true});
  return ps;
}

const estado = {indice: "IAG", peso: "com", destaque: [null, null, null], geo: "uf", ordem: {col: "geo", dir: 1}, cidade2: TOTAL};
// coluna ao lado da cidade: uma de cada vez, pra tabela caber sem rolar pro lado
const GEO_TITULO = {uf: "UF", un: "Unidade de negócio", regional: "Regional"};
const geoDe = cid => cid === TOTAL ? "" : estado.geo === "uf" ? UF[cid] : DADOS.geo[cid][estado.geo];

function cssVar(nome) { return getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(nome).trim(); }
function escuro() { return cssVar("--surface-1") !== "#ffffff"; }
function valor(ind, cid, ano) { const c = IDX[ind]?.[cid]?.[ano]; return c ? {v: c[estado.peso], n: c.n} : {v: null, n: 0}; }

// ── escala sequencial (um tom só, azul), clara -> escura no tema claro; no escuro, perto do fundo = valor baixo
const RAMPA_CLARO = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96"];
const RAMPA_ESCURO = ["#0e3d7e", "#0f4a96", "#1757ac", "#1b64be", "#2370cd", "#257de0", "#338ced", "#519ced", "#6aabf1", "#84b9f3", "#9dc8f7", "#b6d5f8"];
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function corEscala(t) {
  const r = escuro() ? RAMPA_ESCURO : RAMPA_CLARO;
  const x = Math.max(0, Math.min(1, t)) * (r.length - 1), i = Math.min(Math.floor(x), r.length - 2), f = x - i;
  const a = hex2rgb(r[i]), b = hex2rgb(r[i + 1]);
  const c = a.map((v, k) => Math.round(v + (b[k] - v) * f));
  const lum = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255;
  return {bg: `rgb(${c.join(",")})`, fg: lum < 0.55 ? "#ffffff" : "#0b0b0b"};
}
// variação: verde = subiu, laranja = caiu; mais forte quanto maior a mudança (relativa à maior da tabela)
// p.p. da escala: 1 = 0%, 5 = 100%, então 1 ponto = 25 p.p. (aparece ao passar o mouse; na célula fica o ponto da escala)
const fmtPP = v => (v == null ? "—" : fmtSinal(v * 25) + " p.p.");
function pintaVar(td, vr, maxAbs) {
  td.textContent = fmtSinal(vr.v) + (vr.pequena ? "*" : "");
  td.className = "var";
  if (vr.v == null) return;
  td.title = `${fmtSinal(vr.v)} ponto(s) da escala = ${fmtPP(vr.v)} (escala 1 = 0%, 5 = 100%)` + (vr.pequena ? " · base pequena" : "");
  if (vr.pequena || Math.abs(vr.v) < 0.005) return;  // base pequena: sem cor, pra não chamar atenção pra ruído
  const [r, g, b] = hex2rgb(cssVar(vr.v > 0 ? "--sobe" : "--cai"));
  const a = 0.18 + 0.62 * Math.min(1, Math.abs(vr.v) / (maxAbs || 1));
  td.style.background = `rgba(${r},${g},${b},${a.toFixed(2)})`;
}
function pintaEscala(el, lo, hi) {
  el.textContent = "";
  const r = escuro() ? RAMPA_ESCURO : RAMPA_CLARO;
  const t1 = document.createElement("span"); t1.textContent = fmt(lo);
  const bar = document.createElement("span"); bar.className = "bar"; bar.style.background = `linear-gradient(90deg, ${r.join(",")})`;
  const t2 = document.createElement("span"); t2.textContent = fmt(hi);
  const nota = document.createElement("span"); nota.textContent = "   * menos de 30 respostas naquela cidade e ano";
  const sv = document.createElement("span"); sv.className = "sw"; sv.style.background = cssVar("--sobe");
  const tv = document.createElement("span"); tv.textContent = "subiu";
  const sl = document.createElement("span"); sl.className = "sw"; sl.style.background = cssVar("--cai");
  const tl = document.createElement("span"); tl.textContent = "caiu (variação em pontos da escala; em p.p. ao passar o mouse)";
  el.append(t1, bar, t2, nota, sv, tv, sl, tl);
}

// ── controles
const selIndice = document.getElementById("selIndice");
for (const [rotulo, lista] of [["Série 2022 a 2026", DADOS.historicos], ["Só 2026 (medida nova, sem série)", DADOS.so2026]]) {
  const g = document.createElement("optgroup"); g.label = rotulo;
  for (const ind of lista) g.append(new Option(`${ind} · ${DADOS.nomes[ind]}`, ind));
  selIndice.add(g);
}
selIndice.value = estado.indice;
selIndice.onchange = () => { estado.indice = selIndice.value; tudo(); };
const btnCom = document.getElementById("btnCom"), btnSem = document.getElementById("btnSem");
function setPeso(p) { estado.peso = p; btnCom.setAttribute("aria-pressed", p === "com"); btnSem.setAttribute("aria-pressed", p === "sem"); tudo(); }
btnCom.onclick = () => setPeso("com"); btnSem.onclick = () => setPeso("sem");
const selCidade = document.getElementById("selCidade");
selCidade.add(new Option("Escolha uma cidade…", ""));
for (const c of CIDADES) selCidade.add(new Option(c, c));
selCidade.onchange = () => { if (selCidade.value) alterna(selCidade.value); selCidade.value = ""; };
const selCidade2 = document.getElementById("selCidade2");
selCidade2.add(new Option(TOTAL, TOTAL));
for (const c of CIDADES) selCidade2.add(new Option(c, c));
selCidade2.onchange = () => { estado.cidade2 = selCidade2.value; tabelaCidade(); };

const botoesGeo = [...document.querySelectorAll("#segGeo button")];
for (const b of botoesGeo) b.onclick = () => {
  estado.geo = b.dataset.geo;
  for (const x of botoesGeo) x.setAttribute("aria-pressed", x === b);
  tabela();
};

// destaque: a cor segue a cidade (vaga fixa até ela sair), nunca a posição na lista
function alterna(cid) {
  const aviso = document.getElementById("aviso"); aviso.textContent = "";
  const i = estado.destaque.indexOf(cid);
  if (i >= 0) estado.destaque[i] = null;
  else { const livre = estado.destaque.indexOf(null); if (livre < 0) { aviso.textContent = "No máximo 3 cidades destacadas. Tire uma pra pôr outra."; return; } estado.destaque[livre] = cid; }
  grafico(); chips(); tabela();
}
function chips() {
  const el = document.getElementById("chips"); el.textContent = "";
  estado.destaque.forEach((c, i) => {
    if (!c) return;
    const ch = document.createElement("span"); ch.className = "chip";
    const k = document.createElement("span"); k.className = "key"; k.style.background = cssVar(`--series-${i + 1}`);
    const t = document.createElement("span"); t.textContent = c;
    const b = document.createElement("button"); b.textContent = "×"; b.setAttribute("aria-label", `Tirar ${c} do destaque`); b.onclick = () => alterna(c);
    ch.append(k, t, b); el.append(ch);
  });
}

// ── gráfico
function faixaY(ind) {
  const vs = [];
  for (const c of Object.keys(IDX[ind])) for (const a of ANOS_DE[ind]) { const x = valor(ind, c, a).v; if (x != null) vs.push(x); }
  const lo = Math.min(...vs), hi = Math.max(...vs), pad = (hi - lo) * 0.08 || 0.1;
  return [lo - pad, hi + pad];
}
function serie(cid) {
  const ys = [], cd = [], sym = [];
  for (const a of ANOS_DE[estado.indice]) {
    const {v, n} = valor(estado.indice, cid, a);
    ys.push(v); cd.push([cid, fmtInt(n), n < MIN_N ? " · base pequena" : "", fmt(v)]); sym.push(n < MIN_N ? "circle-open" : "circle");
  }
  return {ys, cd, sym};
}
function grafico() {
  const ind = estado.indice, surf = cssVar("--surface-1"), tp = cssVar("--text-primary"), ts = cssVar("--text-secondary");
  const hover = "<b>%{customdata[3]}</b><br>%{customdata[0]} · %{x}<br>n = %{customdata[1]}%{customdata[2]}<extra></extra>";
  const traces = [];
  CIDADES.forEach((c, i) => {
    if (estado.destaque.includes(c)) return;
    const s = serie(c);
    traces.push({x: ANOS_DE[ind], y: s.ys, customdata: s.cd, type: "scatter", mode: ANOS_DE[ind].length > 1 ? "lines" : "markers", marker: {color: cssVar("--context"), size: 6}, name: "Outras cidades", legendgroup: "outras",
      showlegend: !traces.some(t => t.legendgroup === "outras"), line: {color: cssVar("--context"), width: 1}, hovertemplate: hover, connectgaps: false});
  });
  const linha = (cid, cor) => {
    const s = serie(cid);
    return {x: ANOS_DE[ind], y: s.ys, customdata: s.cd, type: "scatter", mode: "lines+markers", name: cid,
      line: {color: cor, width: 2}, marker: {size: 9, color: cor, symbol: s.sym, line: {color: cor, width: 2}}, hovertemplate: hover};
  };
  traces.push(linha(TOTAL, tp));
  estado.destaque.forEach((c, i) => { if (c) traces.push(linha(c, cssVar(`--series-${i + 1}`))); });

  // rótulos no fim da linha só quando não se encostam (a legenda e a tabela cobrem o resto)
  const [y0, y1] = faixaY(ind), anots = [];
  const estreito = document.getElementById("grafico").clientWidth < 640;  // no celular a legenda basta: sem rótulo no fim
  const fins = traces.filter(t => t.mode === "lines+markers").map(t => ({nome: t.name, y: t.y[t.y.length - 1]})).filter(f => f.y != null).sort((a, b) => a.y - b.y);
  let anterior = -Infinity;
  for (const f of (estreito ? [] : fins)) {
    if (f.y - anterior < (y1 - y0) * 0.06) continue;
    anots.push({x: ANOS_DE[ind].length - 1, y: f.y, xanchor: "left", xshift: 12, text: f.nome, showarrow: false, font: {size: 12, color: tp}});
    anterior = f.y;
  }
  const layout = {
    paper_bgcolor: surf, plot_bgcolor: surf, separators: ",.", margin: {l: 52, r: estreito ? 16 : 150, t: 8, b: 36},
    font: {family: 'system-ui, -apple-system, "Segoe UI", sans-serif', size: 12, color: ts},
    xaxis: {type: "category", range: ANOS_DE[ind].length > 1 ? [-0.25, ANOS_DE[ind].length - 0.75] : [-0.5, 0.5], autorange: false, showgrid: false, linecolor: cssVar("--axis"), ticks: "", fixedrange: true},
    yaxis: {range: [y0, y1], title: {text: "Média (1 a 5)", font: {size: 12, color: ts}}, gridcolor: cssVar("--grid"), zeroline: false, tickformat: ".1f", fixedrange: true},
    legend: {orientation: "h", x: 0, y: 1.08, font: {color: ts}}, hovermode: "closest",
    hoverlabel: {bgcolor: surf, bordercolor: cssVar("--axis"), font: {color: tp, family: 'system-ui, -apple-system, "Segoe UI", sans-serif'}},
    annotations: anots, showlegend: true
  };
  const el = document.getElementById("grafico");
  el.setAttribute("aria-label", `Gráfico do ${ind} por ano (${ANOS_DE[ind].join(", ")}), nas 34 cidades da PLENA. Os valores estão na tabela abaixo.`);
  Plotly.react(el, traces, layout, {displaylogo: false, responsive: true,
    modeBarButtonsToRemove: ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d"],
    toImageButtonOptions: {filename: `${ind}_plena_34_cidades`}});
  if (!el._clique) { el.on("plotly_click", e => { const c = e.points?.[0]?.customdata?.[0]; if (c && c !== TOTAL) alterna(c); }); el._clique = true; }
  document.getElementById("tituloGrafico").textContent = `${ind} · ${DADOS.nomes[ind]}`;
  const so26 = DADOS.so2026.includes(ind) ? " Só 2026: medida nova, sem série pra comparar." : "";
  document.getElementById("subGrafico").textContent = `${estado.peso === "com" ? "Com peso" : "Sem peso"}. ${escuro() ? "Branco" : "Preto"}: total das 34 cidades. Cinza: cada cidade (clique numa pra destacar). Ponto vazado: menos de 30 respostas.${so26}`;
}

// ── tabela cidade × ano
function variacao(ind, cid, anoA, anoB) {
  const a = valor(ind, cid, anoA), b = valor(ind, cid, anoB);
  return (a.v == null || b.v == null) ? {v: null, pequena: false} : {v: b.v - a.v, pequena: a.n < MIN_N || b.n < MIN_N};
}
function maxAbsVar(inds, cids, ps) {
  let m = 0;
  for (const ind of inds) for (const cid of cids) for (const p of ps(ind)) { const vr = variacao(ind, cid, p.a, p.b); if (vr.v != null && !vr.pequena) m = Math.max(m, Math.abs(vr.v)); }
  return m;
}
function celula(td, v, n, lo, hi) {
  td.textContent = fmt(v) + (n < MIN_N && v != null ? "*" : "");
  td.title = `n = ${fmtInt(n)}${n < MIN_N ? " (base pequena)" : ""}`;
  if (v == null) return;
  const c = corEscala((v - lo) / (hi - lo || 1));
  td.style.background = c.bg; td.style.color = c.fg;
  if (n < MIN_N) { td.classList.add("small"); td.style.opacity = "0.55"; }
}
function tabela() {
  const ind = estado.indice, t = document.getElementById("tabela"); t.textContent = "";
  const anos = ANOS_DE[ind], ps = pares(anos);
  const vs = []; for (const c of CIDADES) for (const a of anos) { const x = valor(ind, c, a).v; if (x != null) vs.push(x); }
  const lo = Math.min(...vs), hi = Math.max(...vs);
  const maxAbs = maxAbsVar([ind], CIDADES, () => ps);
  const cols = [{k: "cidade", t: "Cidade", txt: true}, {k: "geo", t: GEO_TITULO[estado.geo], txt: true}, ...anos.map(a => ({k: a, t: a})),
                ...ps.map(p => ({k: `var:${p.a}:${p.b}`, t: p.t, var: true}))];
  const thead = t.createTHead().insertRow();
  for (const c of cols) {
    const th = document.createElement("th"); th.textContent = c.t; th.tabIndex = 0; if (c.txt) th.className = "txt"; if (c.var) { th.className = "var"; th.title = "Variação em pontos da escala de 1 a 5. Passe o mouse na célula pra ver em p.p. (1 ponto = 25 p.p.)"; }
    if (estado.ordem.col === c.k) th.setAttribute("aria-sort", estado.ordem.dir > 0 ? "ascending" : "descending");
    const ordena = () => { estado.ordem = {col: c.k, dir: estado.ordem.col === c.k ? -estado.ordem.dir : (c.txt ? 1 : -1)}; tabela(); };
    th.onclick = ordena; th.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ordena(); } };
    thead.append(th);
  }
  const chave = cid => {
    const k = estado.ordem.col;
    if (k === "cidade") return cid; if (k === "geo") return geoDe(cid) + " " + cid;
    if (k.startsWith("var:")) { const [, a, b] = k.split(":"); return variacao(ind, cid, a, b).v; } return valor(ind, cid, k).v;
  };
  const linhas = [...CIDADES].sort((a, b) => {
    const x = chave(a), y = chave(b);
    if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1;
    return (typeof x === "string" ? x.localeCompare(y, "pt-BR") : x - y) * estado.ordem.dir;
  });
  const tb = t.createTBody();
  for (const cid of [TOTAL, ...linhas]) {
    const tr = tb.insertRow(); if (cid === TOTAL) tr.className = "total";
    const td0 = tr.insertCell(); td0.className = "txt";
    const slot = estado.destaque.indexOf(cid);
    if (slot >= 0) { const m = document.createElement("span"); m.className = "mark"; m.style.background = cssVar(`--series-${slot + 1}`); td0.append(m); }
    td0.append(document.createTextNode(cid));
    const td1 = tr.insertCell(); td1.className = "txt geo";
    const caixa = document.createElement("div"); caixa.textContent = geoDe(cid); td1.append(caixa);
    for (const a of anos) { const {v, n} = valor(ind, cid, a); const td = tr.insertCell(); if (cid === TOTAL) { td.textContent = fmt(v); td.title = `n = ${fmtInt(n)}`; } else celula(td, v, n, lo, hi); }
    for (const p of ps) pintaVar(tr.insertCell(), variacao(ind, cid, p.a, p.b), maxAbs);
    if (cid !== TOTAL) { tr.tabIndex = 0; tr.onclick = () => alterna(cid); tr.onkeydown = e => { if (e.key === "Enter") alterna(cid); }; }
  }
  document.getElementById("tituloTabela").textContent = `${ind} por cidade e ano · ${estado.peso === "com" ? "com peso" : "sem peso"}` + (ps.length ? " · variação em pontos da escala" : " · um ano só, sem variação");
  pintaEscala(document.getElementById("escala1"), lo, hi);
}

// ── tabela uma cidade × todos os índices
function tabelaCidade() {
  const cid = estado.cidade2, t = document.getElementById("tabela2"); t.textContent = "";
  const vs = []; for (const ind of DADOS.indices) for (const a of ANOS) { const x = valor(ind, cid, a).v; if (x != null) vs.push(x); }
  const lo = Math.min(...vs), hi = Math.max(...vs);
  // colunas de variação comuns a todos: cada par de anos seguidos + o período 22→26
  const ps = pares(ANOS);
  const maxAbs = maxAbsVar(DADOS.historicos, [cid], () => ps);
  const h = t.createTHead().insertRow();
  for (const c of ["Índice", ...ANOS, ...ps.map(p => p.t)]) { const th = document.createElement("th"); th.textContent = c; th.style.cursor = "default"; if (c === "Índice") th.className = "txt"; else if (!ANOS.includes(c)) th.className = "var"; h.append(th); }
  const tb = t.createTBody();
  const grupo = texto => { const tr = tb.insertRow(); tr.className = "grupo"; const td = tr.insertCell(); td.colSpan = 1 + ANOS.length + ps.length; td.textContent = texto; };
  grupo("Série 2022 a 2026");
  for (const ind of [...DADOS.historicos, null, ...DADOS.so2026]) {
    if (ind === null) { grupo("Só 2026 — medida nova, sem série pra comparar"); continue; }
    const tr = tb.insertRow(); tr.style.cursor = "default";
    const td0 = tr.insertCell(); td0.className = "txt"; td0.textContent = `${ind} · ${DADOS.nomes[ind]}`;
    for (const a of ANOS) { const {v, n} = valor(ind, cid, a); celula(tr.insertCell(), v, n, lo, hi); }
    for (const p of ps) pintaVar(tr.insertCell(), variacao(ind, cid, p.a, p.b), maxAbs);
  }
  document.getElementById("subCidade").textContent = `${cid} · ${estado.peso === "com" ? "com peso" : "sem peso"}. A cor compara os índices desta cidade entre si.`;
  pintaEscala(document.getElementById("escala2"), lo, hi);
}

// ── CSV (ponto e vírgula e vírgula decimal, pra abrir direto no Excel em português)
document.getElementById("btnCsv").onclick = () => {
  const num = v => v == null ? "" : String(v).replace(".", ",");
  const linhas = [["indice", "nome_indice", "cidade", "uf", "unidade_negocio", "regional", "ano", "media_com_peso", "media_sem_peso", "n", "base_pequena"].join(";")];
  for (const l of DADOS.linhas) linhas.push([l.indice, DADOS.nomes[l.indice], l.cidade, l.uf, DADOS.geo[l.cidade]?.un ?? "", DADOS.geo[l.cidade]?.regional ?? "", l.ano, num(l.com_peso), num(l.sem_peso), l.n, l.n < MIN_N ? "sim" : "nao"].map(x => `"${String(x).replace(/"/g, '""')}"`).join(";"));
  const blob = new Blob(["﻿" + linhas.join("\r\n")], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "indices_plena_34_cidades.csv";
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

// ── notas
const pctImp = a => { const [imp, tot] = DADOS.iacomImputado[a]; return Math.round(100 * imp / tot) + "%"; };
const NOTAS = [
  ["O que entra: ", "operação PLENA, 34 cidades com entrevistas nos cinco anos (2022 a 2026). Os nomes das cidades foram comparados sem acento e sem diferença de maiúscula, porque o banco escreve, por exemplo, “Rio De Janeiro” em 2023–2024 e “Rio de Janeiro” nos outros anos."],
  ["Cálculo: ", "a mesma função da aba Índices do app (compute_index_trend), no banco df_completo_2026.parquet (md5 " + DADOS.md5 + "). O IAG é a média da P46; os outros usam a coluna de média do próprio índice. ISDE, ICCE e ICTE não estão no app: usam a mesma conta (média ponderada pelo PESO de quem respondeu)."],
  ["Com peso e sem peso: ", "dentro de cada cidade e ano, todas as entrevistas têm o mesmo PESO, então o valor de cada cidade é igual com e sem peso. O botão só muda o total das 34 cidades, que mistura cidades com pesos diferentes."],
  ["Total das 34 cidades: ", "todas as entrevistas dessas cidades juntas. Não é a média simples das 34 cidades."],
  ["Base pequena (*): ", "menos de 30 respostas naquela cidade e ano. O valor aparece, mas muda muito com poucas pessoas. No gráfico o ponto fica vazado e na tabela a célula fica mais clara. O n de cada célula aparece ao passar o mouse."],
  ["IACOM em 2025: ", "pela regra do app, quem não teve contato com a comunicação da empresa entra no IACOM com nota 3. A parte das entrevistas que entra assim muda muito de um ano pro outro: " + ANOS.map(a => a + ": " + pctImp(a)).join(", ") + ". Em 2025 a maioria entra como 3, então o IACOM de 2025 fica puxado pra 3. Compare 2025 com os outros anos com cuidado."],
  ["Variação: ", "diferença entre dois anos em pontos da escala de 1 a 5 (ex.: de 3,65 pra 3,80 = +0,15). Ao passar o mouse aparece também em pontos percentuais da escala (p.p.): convertendo a escala pra 0 a 100% (nota 1 = 0%, 5 = 100%), cada 1 ponto vale 25 p.p. — ex.: −0,40 ponto = −10 p.p. (o p.p. sai da diferença sem arredondar, por isso pode diferir um pouco de multiplicar o número da célula por 25) Atenção: esse % é “quanto da escala”, não % de pessoas (não é top-2 box). Há uma coluna pra cada par de anos seguidos e uma pro período todo. Verde = subiu, laranja = caiu; quanto mais forte a cor, maior a mudança. Com * (e sem cor) quando um dos dois anos tem base pequena."],
  ["ISDE: ", "P23 do banco (satisfação com o destino do esgoto, de 1 a 5). A coluna de média veio vazia em 2026, mas a resposta existe; em 2026 a média foi montada da resposta (Totalmente insatisfeito = 1 … Totalmente satisfeito = 5). Em 2022 e 2023 o arquivo tem cerca de 1.700 entrevistas (de 93 mil, todas as operações) em que a resposta e a média não batem; usamos a média do banco, como o app."],
  ["ICCE e ICTE: ", "só 2026. A pergunta de confiança na coleta e no tratamento de 2022 a 2025 (P26 e P26.1) nunca foi feita na PLENA, só em PPPs e no Crato, e em 2026 não tem resposta nem no arquivo original. Em 2026 a confiança existe como o indicador IMCE/IMCT do banco: a média de 3 frases de concordância (coleta: a coleta funciona na minha casa, a empresa faz manutenção na rede, a empresa tem cuidado com a coleta; tratamento: confio que o esgoto é tratado, a cidade tem estrutura pra tratar, o tratamento limpa o esgoto). Recalculada por pessoa, cai na faixa do indicador do banco em 100% das entrevistas."],
  ["Unidade de negócio e Regional: ", "divisão da empresa, conforme a lista recebida em 27/11/2026, aplicada igual aos cinco anos. Não são as grandes regiões do IBGE (ex.: Teresina e Timon estão na Regional Norte). O painel tem só parte das cidades de cada regional, então os números de uma regional aqui não representam a regional inteira."],
  ["UF de Novo Progresso: ", "Pará. O arquivo de origem tinha “Mato Grosso” em 2022; corrigido no banco desde 25/11."],
  ["Gerado em: ", DADOS.geradoEm + ", com tools/painel_indices/calcular.py e montar_html.py."]
];
const ul = document.getElementById("listaNotas");
for (const [b, t] of NOTAS) { const li = document.createElement("li"); const s = document.createElement("b"); s.textContent = b; li.append(s, document.createTextNode(t)); ul.append(li); }

function tudo() { grafico(); chips(); tabela(); tabelaCidade(); }
tudo();
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", tudo);
</script>
</body>
</html>
"""

html = HTML.replace("__PLOTLY__", po.get_plotlyjs()).replace("__DADOS__", json.dumps(dados, ensure_ascii=False))
saida = AQUI / "indices_plena_34_cidades.html"
saida.write_text(html, encoding="utf-8")
print(f"{len(html) / 1e6:.1f} MB ->", saida)
