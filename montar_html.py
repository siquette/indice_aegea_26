"""
montar_html.py — painel "Índices PLENA, 34 cidades" (passo 2 de 2).

Lê o `dados.json` que o `calcular.py` grava e escreve
`indices_plena_34_cidades.html`: um arquivo só, com o Plotly dentro, que
abre em qualquer navegador sem internet e sem Python. Toda a interação
(trocar índice, peso, destacar cidade, ordenar, baixar CSV) é JavaScript
na própria página.

Rodar depois do calcular.py:  python tools/painel_indices/montar_html.py

A aba "Entenda a variação" (texto, desenhos e script) fica em
`aba_variacao.html`, na mesma pasta; este script cola o conteúdo na página.

Unidade de negócio e Regional de cada cidade vêm do `cidades_unidades.csv`
(mesma pasta). É a divisão da empresa, não a do IBGE.

Subtotais (30/11): em "Ver por: Unidade / Regional" a página junta as
cidades de cada grupo usando as somas que o `calcular.py` grava em cada
linha (nunca a média das médias). Só entram as cidades do painel.

Cores: o nível do índice em cada ano usa uma rampa azul (um tom só, claro
= baixo, escuro = alto). A VARIAÇÃO entre anos usa verde (subiu) e
laranja (caiu), mais forte quanto maior a mudança -- pedido do Ro, 26/11.
Por padrão a diferença é em pontos da escala de 1 a 5 (os índices são
médias, não %).

"Diferença em" (30/11): nas colunas de diferença das duas tabelas, quem lê
escolhe entre ponto da escala (abre assim), pontos percentuais da escala
(pontos x 25) e variação relativa ((final - inicial) / inicial). Cada pessoa
está acostumada com um método. Notas, gráfico e CSV não mudam. Cor e ordenação
das colunas de diferença seguem o método escolhido.

A aba "Como é calculado" (30/11), pra quem quer conferir a conta, fica em
`aba_calculo.html`, na mesma pasta. Ela mostra a fração da média, os três
métodos de diferença e o código usado.

Filtro por pergunta (07/12): no alto da página, valem pras três abas. Escolhe-se UMA
pergunta (a lista vem do `dados.json`, campo `filtros`, que o `calcular.py` monta a
partir de `PERGUNTAS_FILTRO`) e uma resposta dela. O `calcular.py` grava as somas de
cada resposta (campo `filtro` de cada linha) e a página só troca qual conjunto está
lendo, sem recalcular resposta por resposta. O CSV baixado é o do filtro ligado.
Pergunta nova = uma entrada nova no `calcular.py`; esta página não precisa mudar.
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


def montar_grupos(caminho: Path, unidades: dict[str, dict[str, str]],
                  cidades: list[str]) -> tuple[list[dict], list[str]]:
    """Recortes que a página sabe somar: regionais, unidades de negócio e o "ADR - TOTAL" da lista.

    Em cada grupo, `cidades` são as que estão no painel e `naLista` é quantos
    municípios o grupo tem na lista da empresa (pra mostrar "5 de 22").
    Devolve também os nomes dos grupos sem nenhuma cidade no painel.
    """
    painel = {chave_cidade(c): c for c in cidades}

    def grupo(nivel: str, nome: str, regional: str, chaves: list[str]) -> dict:
        return {"id": f"g:{nivel}:{nome}", "nivel": nivel, "nome": nome, "regional": regional,
                "cidades": sorted(painel[k] for k in chaves if k in painel), "naLista": len(chaves)}

    todos = []
    for nivel, campo in (("re", "regional"), ("un", "un")):
        membros: dict[str, list[str]] = {}
        for k, u in unidades.items():  # na ordem da lista
            membros.setdefault(u[campo], []).append(k)
        todos += [grupo(nivel, nome, unidades[ks[0]]["regional"], ks) for nome, ks in membros.items()]

    # Linha da lista sem cidade ("ADR - TOTAL"): soma das unidades que começam com "ADR - "
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        totais = [l["UNIDADE DE NEGÓCIO"].strip() for l in csv.DictReader(f, delimiter=";") if not l["CIDADE"].strip()]
    for nome in totais:
        prefixo = nome.removesuffix("TOTAL")
        partes = [i for i, g in enumerate(todos) if g["nivel"] == "un" and g["nome"].startswith(prefixo)]
        if not partes:
            raise SystemExit(f"{caminho.name}: '{nome}' não tem nenhuma unidade começando com '{prefixo}'.")
        chaves = [k for k, u in unidades.items() if u["un"].startswith(prefixo)]
        novo = grupo("un", nome, todos[partes[0]]["regional"], chaves)
        novo["somaDeUnidades"] = True  # fica de fora do "Marcar todas", pra não contar cidade 2 vezes
        todos.insert(partes[-1] + 1, novo)

    return [g for g in todos if g["cidades"]], [g["nome"] for g in todos if not g["cidades"]]


SOMAS = ("soma_nota", "soma_peso", "soma_nota_peso")
if any(c not in j["linhas"][0] for c in SOMAS):
    raise SystemExit("dados.json sem as somas dos subtotais: rode o calcular.py novo antes.")
if "codigo" not in j:
    raise SystemExit("dados.json sem o código da aba 'Como é calculado': rode o calcular.py novo antes.")
if "filtro" not in j["linhas"][0] or "filtros" not in j:
    raise SystemExit("dados.json sem o filtro por pergunta (campo 'filtro' nas linhas e 'filtros'): rode o calcular.py novo antes.")

for l in j["linhas"]:
    l["uf"] = uf_bonita(l["uf"])

unidades = ler_unidades(AQUI / "cidades_unidades.csv")
cidades_painel = sorted({l["cidade"] for l in j["linhas"] if l["uf"]})  # o Total não tem UF
sem_par = [c for c in cidades_painel if chave_cidade(c) not in unidades]
if sem_par:
    raise SystemExit("Cidades sem linha no cidades_unidades.csv: " + ", ".join(sem_par))

grupos, grupos_fora = montar_grupos(AQUI / "cidades_unidades.csv", unidades, cidades_painel)

dados = {"grupos": grupos, "gruposFora": grupos_fora, "linhas": j["linhas"], "historicos": j["indices_historicos"], "so2026": j["indices_2026"],
         "indices": j["indices_historicos"] + j["indices_2026"], "anos": j["anos"], "nomes": NOMES,
         "md5": j["md5"], "iacomImputado": j["iacom_imputado"], "filtros": j["filtros"], "codigo": j["codigo"],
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
select { min-width: 220px; max-width: 100%; }
.filters > div, .row > div { min-width: 0; max-width: 100%; }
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
.filtro-pergunta { margin: 4px 0 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; }
.filtro-pergunta label { font-size: 12px; color: var(--text-secondary); }
.filtro-pergunta .warn { flex-basis: 100%; min-height: 0; padding: 6px 10px; background: var(--accent-wash); border-radius: 6px; }
.filtro-pergunta .warn[hidden], .filtro-pergunta .seg[hidden] { display: none; }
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
.abas { display: flex; flex-wrap: wrap; gap: 4px; border-bottom: 1px solid var(--axis); margin: 0 0 16px; }
.abas button { border: 0; border-bottom: 3px solid transparent; border-radius: 8px 8px 0 0; background: transparent; color: var(--text-secondary); padding: 8px 14px; }
.abas button[aria-selected="true"] { color: var(--text-primary); font-weight: 600; border-bottom-color: var(--series-1); }
[hidden] { display: none !important; }
.opcoes { display: flex; flex-wrap: wrap; gap: 12px 36px; align-items: flex-start; }
.opcoes fieldset { border: 0; margin: 0; padding: 0; min-width: 0; max-width: 100%; }
.opcoes legend { padding: 0; margin: 0 0 4px; font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.opcoes label { display: flex; gap: 8px; align-items: baseline; padding: 4px 0; cursor: pointer; }
.opcoes input { accent-color: var(--series-1); margin: 0; }
details summary { cursor: pointer; }
#quemEntra { margin-top: 10px; font-size: 13px; color: var(--text-secondary); }
#quemEntra b { color: var(--text-primary); font-weight: 600; }
.mark.juntas { height: 0; border-top: 3px dashed var(--text-primary); border-radius: 0; }
tbody tr.fixa { cursor: default; }
td.vazio { text-align: left; white-space: normal; color: var(--text-secondary); font-weight: 400; }
.dif-linha { display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: center; margin: 0 0 10px; }
.dif-linha .rotulo { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
.dif-linha .hint { flex: 1 1 260px; }
table.larga th, table.larga td { padding-left: 3px; padding-right: 3px; }  /* "−18,3 p.p." é mais largo que "−0,73" */
#tabela2.larga td.txt { white-space: normal; min-width: 280px; }           /* se faltar espaço, o nome do índice quebra a linha */
@media (max-width: 480px) {  /* no celular os três botões empilham */
  .segDif { flex-direction: column; width: 100%; }
  .segDif button + button { border-left: 0; border-top: 1px solid var(--axis); }
}
</style>
</head>
<body>
<div class="viz-root">
<div class="wrap">
  <h1>Índices da operação PLENA, 2022 a 2026</h1>
  <p class="sub">Média de cada índice (escala de 1 a 5) nas 34 cidades da PLENA que têm entrevistas nos cinco anos. Diferença entre os anos: verde subiu, laranja caiu. Acima das tabelas dá pra escolher como ver essa diferença.</p>

  <div class="filtro-pergunta" role="group" aria-labelledby="lblPergunta">
    <label id="lblPergunta" for="selPergunta">Filtro opcional · uma pergunta de cada vez</label>
    <select id="selPergunta"><option value="">Nenhum (todas as respostas)</option></select>
    <div class="seg" id="segResposta" role="group" aria-label="Resposta da pergunta" hidden></div>
    <div class="warn" id="avisoFiltro" role="status" hidden></div>
  </div>

  <div class="abas" role="tablist" aria-label="Partes do painel">
    <button role="tab" id="aba-painel" data-aba="painel" aria-controls="sec-painel" aria-selected="true">Painel</button>
    <button role="tab" id="aba-variacao" data-aba="variacao" aria-controls="sec-variacao" aria-selected="false" tabindex="-1">Entenda a variação</button>
    <button role="tab" id="aba-calculo" data-aba="calculo" aria-controls="sec-calculo" aria-selected="false" tabindex="-1">Como é calculado</button>
  </div>

  <div role="tabpanel" id="sec-painel" aria-labelledby="aba-painel">
  <div class="filters" role="group" aria-label="Filtros">
    <div><label for="selIndice">Índice</label><select id="selIndice"></select></div>
    <div><label id="lblPeso">Peso</label>
      <div class="seg" role="group" aria-labelledby="lblPeso">
        <button id="btnCom" aria-pressed="true">Com peso</button><button id="btnSem" aria-pressed="false">Sem peso</button>
      </div></div>
    <div><label id="lblNivel">Ver por</label>
      <div class="seg" role="group" aria-labelledby="lblNivel" id="segNivel">
        <button data-nivel="cidade" aria-pressed="true">Cidade</button><button data-nivel="un" aria-pressed="false">Unidade</button><button data-nivel="re" aria-pressed="false">Regional</button>
      </div></div>
    <div id="caixaDestaque"><label for="selCidade">Destacar cidade no gráfico (até 3)</label><select id="selCidade"></select></div>
  </div>

  <div class="card" id="cardEscolha" hidden>
    <div class="row">
      <div><h2 id="tituloEscolha"></h2><div class="hint">Marque uma ou várias. Cada uma aparece no gráfico e na tabela; com duas ou mais, aparece também o resultado delas juntas.</div></div>
      <div><button id="btnTodas">Marcar todas</button> <button id="btnLimpar">Limpar</button></div>
    </div>
    <div class="opcoes" id="opcoes"></div>
    <div class="warn" id="notaJuntas" role="status"></div>
    <details id="quemEntra"><summary>Quais cidades entram em cada uma</summary><ul></ul></details>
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
      <div><h2 id="tituloTabela"></h2><div class="hint" id="dicaTabela"></div></div>
      <div id="caixaGeo"><label id="lblGeo" class="hint">Ao lado da cidade</label><br>
        <div class="seg" role="group" aria-labelledby="lblGeo" id="segGeo">
          <button data-geo="uf" aria-pressed="true">UF</button><button data-geo="un" aria-pressed="false">Unidade</button><button data-geo="regional" aria-pressed="false">Regional</button>
        </div></div>
      <button id="btnCsv">Baixar todos os valores (CSV)</button>
    </div>
    <div class="dif-linha">
      <span class="rotulo" id="lblDif1">Diferença em</span>
      <div class="seg segDif" role="group" aria-labelledby="lblDif1">
        <button data-dif="pontos" aria-pressed="true">Ponto da escala</button><button data-dif="pp" aria-pressed="false">Pontos percentuais</button><button data-dif="rel" aria-pressed="false">Variação relativa</button>
      </div>
      <span class="hint dif-explica" id="difExplica1"></span>
    </div>
    <div class="tablewrap"><table id="tabela"></table></div>
    <div class="scale" id="escala1"></div>
  </div>

  <div class="card" id="cardCidade">
    <div class="row">
      <div><h2>Todos os índices de uma cidade ou grupo</h2><div class="hint" id="subCidade"></div></div>
      <div><label for="selCidade2" class="hint">Mostrar</label><br><select id="selCidade2"></select></div>
    </div>
    <div class="dif-linha">
      <span class="rotulo" id="lblDif2">Diferença em</span>
      <div class="seg segDif" role="group" aria-labelledby="lblDif2">
        <button data-dif="pontos" aria-pressed="true">Ponto da escala</button><button data-dif="pp" aria-pressed="false">Pontos percentuais</button><button data-dif="rel" aria-pressed="false">Variação relativa</button>
      </div>
      <span class="hint dif-explica" id="difExplica2"></span>
    </div>
    <div class="tablewrap"><table id="tabela2"></table></div>
    <div class="scale" id="escala2"></div>
  </div>

  <div class="card notes" id="notas">
    <h2 style="color:var(--text-primary)">Como os números foram feitos</h2>
    <ul id="listaNotas"></ul>
  </div>
  </div>

  <div role="tabpanel" id="sec-variacao" aria-labelledby="aba-variacao" hidden>
__ABA_VARIACAO__
  </div>

  <div role="tabpanel" id="sec-calculo" aria-labelledby="aba-calculo" hidden>
__ABA_CALCULO__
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

// ── como mostrar a diferença entre dois anos (colunas de diferença das duas tabelas). As notas não mudam.
// a = nota do ano inicial, b = nota do ano final.
// zero: abaixo disso o número aparece como 0 na tela, e a célula fica sem cor.
const limpa = x => Math.round(x * 1e8) / 1e8;  // tira a sobra do ponto flutuante (ex.: 3,7499999999…)
const sinal1 = x => (Math.abs(x) < 0.05 ? "0,0" : (x > 0 ? "+" : "−") + Math.abs(x).toLocaleString("pt-BR", {minimumFractionDigits: 1, maximumFractionDigits: 1}));
const METODOS = {
  pontos: {nome: "Ponto da escala", titulo: "variação em pontos da escala", valor: (a, b) => b - a, zero: 0.005,
    texto: x => fmtSinal(x), explica: "Nota do ano final menos a do ano inicial, na escala de 1 a 5."},
  // escala 1 = 0% e 5 = 100%, então 1 ponto = 25 p.p.
  pp: {nome: "Pontos percentuais", titulo: "variação em pontos percentuais", valor: (a, b) => limpa((b - a) * 25), zero: 0.05,
    texto: x => sinal1(x) + " p.p.", explica: "Quanto andou na escala (nota 1 = 0%, nota 5 = 100%): 1 ponto = 25 p.p. Não é % de pessoas."},
  rel: {nome: "Variação relativa", titulo: "variação relativa", valor: (a, b) => limpa((b - a) / a * 100), zero: 0.05,
    texto: x => sinal1(x) + "%", explica: "(Final − inicial) ÷ inicial. Atenção: quem caiu ou subiu mais pode não ser o mesmo que em pontos."},
};
const metodo = () => METODOS[estado.dif];

// filtro (id da resposta, ou "todos") -> índice -> cidade -> ano -> {com, sem, n}. Cada filtro tem as suas próprias somas
// (a página não guarda resposta por resposta); IDX é o filtro que está ligado e é daí que tudo lê.
const POR_FILTRO = {};
const UF = {};
for (const l of DADOS.linhas) {
  (((POR_FILTRO[l.filtro] ??= {})[l.indice] ??= {})[l.cidade] ??= {})[l.ano] = {com: l.com_peso, sem: l.sem_peso, n: l.n, k: 1,
    sn: l.soma_nota, sp: l.soma_peso, snp: l.soma_nota_peso};
  UF[l.cidade] = l.uf;
}
const IDX = {};
const CIDADES = Object.keys(UF).filter(c => c !== TOTAL).sort((a, b) => a.localeCompare(b, "pt-BR"));
// anos que cada índice tem (ICCE/ICTE só 2026), pares de anos seguidos e o período todo
const ANOS_DE = {};
const curto = a => a.slice(2);
function pares(anos) {
  const ps = [];
  for (let i = 1; i < anos.length; i++) ps.push({a: anos[i - 1], b: anos[i], t: `${curto(anos[i - 1])}→${curto(anos[i])}`});
  if (anos.length > 2) ps.push({a: anos[0], b: anos[anos.length - 1], t: `Período ${curto(anos[0])}→${curto(anos[anos.length - 1])}`, periodo: true});
  return ps;
}

// ── subtotais: um grupo é a soma das entrevistas das cidades dele (a mesma conta do Total)
const GRUPO = Object.fromEntries(DADOS.grupos.map(g => [g.id, g]));
const JUNTAS = "g:juntas";  // o resultado das opções marcadas, somadas
const arred4 = x => Math.round(x * 1e4) / 1e4;
function somaCidades(ind, cidades, ano) {
  const cs = cidades.map(c => IDX[ind][c]?.[ano]).filter(Boolean);
  if (!cs.length) return null;
  if (cs.length === 1) return cs[0];  // uma cidade só: exatamente o número da linha dela
  const t = cs.reduce((s, x) => ({n: s.n + x.n, sn: s.sn + x.sn, sp: s.sp + x.sp, snp: s.snp + x.snp}), {n: 0, sn: 0, sp: 0, snp: 0});
  // com peso: nota×peso ÷ peso. Sem peso: soma das notas ÷ número de entrevistas. Arredonda só no fim.
  return {com: arred4(t.snp / t.sp), sem: arred4(t.sn / t.n), n: t.n, k: cs.length};
}
function somaGrupo(chave, cidades) {
  for (const ind of DADOS.indices) {
    const porAno = {};
    for (const a of ANOS) { const s = somaCidades(ind, cidades, a); if (s) porAno[a] = s; }
    IDX[ind][chave] = porAno;
  }
}
/** Liga um filtro: troca o que está em IDX (no mesmo objeto, pra todas as abas) e refaz os subtotais. */
function carrega(filtro) {
  for (const ind of DADOS.indices) {
    IDX[ind] = {...(POR_FILTRO[filtro][ind] ?? {})};  // cópia: os subtotais entram nela, não no dado original
    ANOS_DE[ind] = ANOS.filter(a => IDX[ind][TOTAL]?.[a]);  // vazio = ninguém deste filtro respondeu o índice
  }
  for (const g of DADOS.grupos) somaGrupo(g.id, g.cidades);
}
carrega("todos");
const nomeDe = k => k === JUNTAS ? "Marcadas juntas" : GRUPO[k]?.nome ?? k;
const plural = n => n === 1 ? "cidade" : "cidades";
const contagem = g => g.cidades.length < g.naLista ? `${g.cidades.length} de ${g.naLista} cidades` : `${g.cidades.length} ${plural(g.cidades.length)}`;
const NIVEL_TITULO = {un: "Unidade de negócio", re: "Regional"};

const estado = {indice: "IAG", peso: "com", filtro: "todos", dif: "pontos", nivel: "cidade", geo: "uf", ordem: {col: "geo", dir: 1}, ordemGrupo: null, cidade2: TOTAL,
  destaques: {cidade: [null, null, null], un: [null, null, null], re: [null, null, null]},  // quem tem cor no gráfico
  marcados: {un: new Set(), re: new Set()}};
const emGrupo = () => estado.nivel !== "cidade";
const destaque = () => estado.destaques[estado.nivel];
const doNivel = () => DADOS.grupos.filter(g => g.nivel === estado.nivel);
const marcadas = () => emGrupo() ? doNivel().filter(g => estado.marcados[estado.nivel].has(g.id)) : [];
function juntas() {
  const m = marcadas();
  if (m.length < 2) return {mostra: false, aviso: ""};
  const uniao = [...new Set(m.flatMap(g => g.cidades))];
  const maior = m.find(g => g.cidades.length === uniao.length);
  if (maior) return {mostra: false, cidades: uniao, aviso: `${maior.nome} já contém as outras marcadas, por isso não há linha “juntas”.`};
  if (uniao.length === CIDADES.length) return {mostra: false, cidades: uniao, aviso: "As marcadas somam as 34 cidades: juntas, elas são o próprio Total."};
  const repete = uniao.length < m.reduce((s, g) => s + g.cidades.length, 0);
  return {mostra: true, cidades: uniao, aviso: repete ? "Há cidade em mais de uma opção marcada: na linha “juntas” cada cidade conta uma vez só." : ""};
}
// coluna ao lado da cidade: uma de cada vez, pra tabela caber sem rolar pro lado
const GEO_TITULO = {uf: "UF", un: "Unidade de negócio", regional: "Regional"};
const geoDe = cid => cid === TOTAL ? "" : estado.geo === "uf" ? UF[cid] : DADOS.geo[cid][estado.geo];

function cssVar(nome) { return getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(nome).trim(); }
function escuro() { return cssVar("--surface-1") !== "#ffffff"; }
function valor(ind, cid, ano) { const c = IDX[ind]?.[cid]?.[ano]; return c ? {v: c[estado.peso], n: c.n, k: c.k} : {v: null, n: 0, k: 0}; }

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
function pintaVar(td, vr, maxAbs) {
  td.textContent = (vr.v == null ? "—" : metodo().texto(vr.v)) + (vr.pequena ? "*" : "");
  td.className = "var";
  if (vr.v == null) return;
  const tres = Object.values(METODOS).map(m => `${m.nome}: ${m.texto(m.valor(vr.a, vr.b))}`);
  td.title = [`De ${fmt(vr.a)} para ${fmt(vr.b)}`, ...tres].join("\n") + (vr.pequena ? "\nBase pequena" : "");
  if (vr.pequena || Math.abs(vr.v) < metodo().zero) return;  // base pequena: sem cor, pra não chamar atenção pra ruído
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
  const nota = document.createElement("span"); nota.textContent = "   * menos de 30 respostas na célula";
  const sv = document.createElement("span"); sv.className = "sw"; sv.style.background = cssVar("--sobe");
  const tv = document.createElement("span"); tv.textContent = "subiu";
  const sl = document.createElement("span"); sl.className = "sw"; sl.style.background = cssVar("--cai");
  const tl = document.createElement("span"); tl.textContent = "caiu (passe o mouse na célula pra ver os três métodos)";
  el.append(t1, bar, t2, nota, sv, tv, sl, tl);
}

// ── filtro por pergunta (opcional): uma pergunta de cada vez, e uma resposta dela
const FILTRO_FRASE = {todos: ""}, PERGUNTA_DE = {};
for (const p of DADOS.filtros) for (const r of p.respostas) { FILTRO_FRASE[r.id] = r.frase; PERGUNTA_DE[r.id] = p; }
const filtroFrase = (sep = " · ") => estado.filtro === "todos" ? "" : sep + FILTRO_FRASE[estado.filtro];
const temDados = ind => ANOS_DE[ind].length > 0;
/** O índice pedido, ou o primeiro da lista que tenha resposta neste filtro. */
const indiceComDados = (ind, lista) => temDados(ind) ? ind : (lista.find(temDados) ?? ind);
/** Desliga, na lista, os índices que ninguém do filtro respondeu (e escreve isso no nome). */
function marcaSemDados(sel) {
  for (const o of sel.querySelectorAll("option")) {
    const sem = !temDados(o.value);
    o.disabled = sem;
    o.textContent = o.textContent.replace(/ \(sem respostas neste filtro\)$/, "") + (sem ? " (sem respostas neste filtro)" : "");
  }
}
const SEM_DADOS_DE = () => DADOS.indices.filter(i => !temDados(i));

// ── controles
const selIndice = document.getElementById("selIndice");
for (const [rotulo, lista] of [["Série 2022 a 2026", DADOS.historicos], ["Só 2026 (medida nova, sem série)", DADOS.so2026]]) {
  const g = document.createElement("optgroup"); g.label = rotulo;
  for (const ind of lista) g.append(new Option(`${ind} · ${DADOS.nomes[ind]}`, ind));
  selIndice.add(g);
}
selIndice.value = estado.indice;
selIndice.onchange = () => { estado.indice = selIndice.value; tudo(); };
const selPergunta = document.getElementById("selPergunta"), segResposta = document.getElementById("segResposta");
for (const p of DADOS.filtros) selPergunta.add(new Option(p.titulo, p.id));
function avisoFiltro(trocouDe) {
  const aviso = document.getElementById("avisoFiltro"), f = estado.filtro;
  aviso.hidden = f === "todos";
  if (f === "todos") { aviso.textContent = ""; return; }
  const ref = temDados("IM") ? "IM" : DADOS.indices.find(temDados), anos = ANOS_DE[ref] ?? [];
  const ns = ANOS.map(a => IDX[ref]?.[TOTAL]?.[a]?.n).filter(x => x != null);
  let pequenas = 0, vazias = 0;
  for (const c of CIDADES) for (const a of anos) { const x = IDX[ref][c]?.[a]; if (!x) vazias++; else if (x.n < MIN_N) pequenas++; }
  const sem = SEM_DADOS_DE();
  let t = `Filtro ligado: ${FILTRO_FRASE[f]}. O peso de cada pessoa é o de sempre.`;
  if (ns.length) t += ` Total das 34 cidades: de ${fmtInt(Math.min(...ns))} a ${fmtInt(Math.max(...ns))} entrevistas por ano.`;
  if (pequenas || vazias) t += ` Contando pelo ${ref}, de ${CIDADES.length * anos.length} combinações de cidade e ano, ${pequenas} têm menos de ${MIN_N} respostas (marcadas com *) e ${vazias} não têm nenhuma.`;
  if (sem.length) t += ` Sem nenhuma resposta neste grupo: ${sem.join(", ")} (ficam desligados na lista).`;
  if (PERGUNTA_DE[f].nota) t += " " + PERGUNTA_DE[f].nota;
  if (trocouDe) t += ` No Painel, ao ligar o filtro, o ${trocouDe} (sem respostas neste grupo) foi trocado por ${estado.indice}.`;
  aviso.textContent = t;
}
function montaRespostas(perg) {
  segResposta.textContent = ""; segResposta.hidden = !perg;
  for (const r of perg?.respostas ?? []) {
    const bt = document.createElement("button"); bt.dataset.filtro = r.id; bt.textContent = r.rotulo; bt.setAttribute("aria-pressed", "false");
    bt.onclick = () => setFiltro(r.id); segResposta.append(bt);
  }
}
function setFiltro(f) {
  estado.filtro = f; carrega(f);
  const perg = PERGUNTA_DE[f] ?? null;
  if (selPergunta.value !== (perg?.id ?? "")) selPergunta.value = perg?.id ?? "";
  if (segResposta.dataset.pergunta !== (perg?.id ?? "")) { montaRespostas(perg); segResposta.dataset.pergunta = perg?.id ?? ""; }
  for (const bt of segResposta.querySelectorAll("button")) bt.setAttribute("aria-pressed", bt.dataset.filtro === f);
  const antes = estado.indice;
  estado.indice = indiceComDados(estado.indice, DADOS.indices);
  marcaSemDados(selIndice); selIndice.value = estado.indice;
  avisoFiltro(estado.indice !== antes ? antes : null);
  tudo();
  document.dispatchEvent(new CustomEvent("filtro-mudou"));  // as outras abas se redesenham
}
// escolher a pergunta liga a primeira resposta dela; "Nenhum" volta pra todas as respostas
selPergunta.onchange = () => setFiltro(DADOS.filtros.find(p => p.id === selPergunta.value)?.respostas[0].id ?? "todos");
const btnCom = document.getElementById("btnCom"), btnSem = document.getElementById("btnSem");
function setPeso(p) { estado.peso = p; btnCom.setAttribute("aria-pressed", p === "com"); btnSem.setAttribute("aria-pressed", p === "sem"); tudo(); }
btnCom.onclick = () => setPeso("com"); btnSem.onclick = () => setPeso("sem");
const selCidade = document.getElementById("selCidade");
selCidade.add(new Option("Escolha uma cidade…", ""));
for (const c of CIDADES) selCidade.add(new Option(c, c));
selCidade.onchange = () => { if (selCidade.value) alterna(selCidade.value); selCidade.value = ""; };
const selCidade2 = document.getElementById("selCidade2");
selCidade2.add(new Option(TOTAL, TOTAL));
for (const [rotulo, itens] of [["Regional", DADOS.grupos.filter(g => g.nivel === "re").map(g => [g.nome, g.id])],
    ["Unidade de negócio", DADOS.grupos.filter(g => g.nivel === "un").map(g => [g.nome, g.id])], ["Cidade", CIDADES.map(c => [c, c])]]) {
  const og = document.createElement("optgroup"); og.label = rotulo;
  for (const [texto, v] of itens) og.append(new Option(texto, v));
  selCidade2.add(og);
}
selCidade2.onchange = () => { estado.cidade2 = selCidade2.value; tabelaCidade(); };

const botoesDif = [...document.querySelectorAll(".segDif button")];
for (const b of botoesDif) b.onclick = () => {
  estado.dif = b.dataset.dif;
  tabela(); tabelaCidade();
};
// marca o botão nos dois seletores, explica o método e aperta as tabelas quando o número é mais largo
function seletorDif() {
  for (const b of botoesDif) b.setAttribute("aria-pressed", b.dataset.dif === estado.dif);
  for (const el of document.querySelectorAll(".dif-explica")) el.textContent = metodo().explica;
  for (const id of ["tabela", "tabela2"]) document.getElementById(id).classList.toggle("larga", estado.dif !== "pontos");
}

const botoesGeo = [...document.querySelectorAll("#segGeo button")];
for (const b of botoesGeo) b.onclick = () => {
  estado.geo = b.dataset.geo;
  for (const x of botoesGeo) x.setAttribute("aria-pressed", x === b);
  tabela();
};

// destaque: a cor segue a cidade ou o grupo (vaga fixa até sair), nunca a posição na lista
function alterna(cid) {
  const aviso = document.getElementById("aviso"); aviso.textContent = "";
  const d = destaque(), i = d.indexOf(cid);
  if (i >= 0) d[i] = null;
  else {
    const livre = d.indexOf(null);
    if (livre < 0) { aviso.textContent = emGrupo() ? "No máximo 3 com cor. Tire a cor de uma pra pôr em outra." : "No máximo 3 cidades destacadas. Tire uma pra pôr outra."; return; }
    d[livre] = cid;
  }
  grafico(); chips(); tabela();
}

// ── "Ver por": cidade (como sempre), unidade de negócio ou regional
const botoesNivel = [...document.querySelectorAll("#segNivel button")];
for (const b of botoesNivel) b.onclick = () => {
  estado.nivel = b.dataset.nivel; estado.ordemGrupo = null;
  for (const x of botoesNivel) x.setAttribute("aria-pressed", x === b);
  document.getElementById("aviso").textContent = "";
  opcoes(); tudo();
};
function marca(id, ligado) {
  const m = estado.marcados[estado.nivel], d = destaque();
  if (ligado) { m.add(id); const livre = d.indexOf(null); if (livre >= 0 && !d.includes(id)) d[livre] = id; }  // as 3 primeiras ganham cor
  else { m.delete(id); const i = d.indexOf(id); if (i >= 0) d[i] = null; }
}
function opcoes() {
  const caixa = document.getElementById("opcoes"), lista = document.querySelector("#quemEntra ul");
  caixa.textContent = ""; lista.textContent = "";
  if (!emGrupo()) return;
  document.getElementById("tituloEscolha").textContent = estado.nivel === "un" ? "Quais unidades de negócio?" : "Quais regionais?";
  const blocos = new Map();  // unidades separadas por regional; regionais num bloco só
  for (const g of doNivel()) {
    const titulo = estado.nivel === "un" ? g.regional : "Regional";
    if (!blocos.has(titulo)) blocos.set(titulo, []);
    blocos.get(titulo).push(g);
  }
  for (const [titulo, gs] of blocos) {
    const fs = document.createElement("fieldset"), lg = document.createElement("legend"); lg.textContent = titulo; fs.append(lg);
    for (const g of gs) {
      const rotulo = document.createElement("label"), cx = document.createElement("input");
      cx.type = "checkbox"; cx.value = g.id; cx.checked = estado.marcados[estado.nivel].has(g.id);
      cx.onchange = () => { document.getElementById("aviso").textContent = ""; marca(g.id, cx.checked); tudo(); };
      const t = document.createElement("span"); t.textContent = g.nome + " ";
      const q = document.createElement("span"); q.className = "hint"; q.textContent = `· ${contagem(g)}`; t.append(q);
      rotulo.append(cx, t); fs.append(rotulo);
      const li = document.createElement("li"), b = document.createElement("b"); b.textContent = `${g.nome} (${contagem(g)}): `;
      li.append(b, document.createTextNode(g.cidades.join(", "))); lista.append(li);
    }
    caixa.append(fs);
  }
}
function marcaVarias(ids) {
  estado.marcados[estado.nivel].clear(); destaque().fill(null);
  for (const id of ids) marca(id, true);
  document.getElementById("aviso").textContent = ""; opcoes(); tudo();
}
document.getElementById("btnTodas").onclick = () => marcaVarias(doNivel().filter(g => !g.somaDeUnidades).map(g => g.id));
document.getElementById("btnLimpar").onclick = () => marcaVarias([]);
function chips() {
  const el = document.getElementById("chips"); el.textContent = "";
  destaque().forEach((c, i) => {
    if (!c) return;
    const ch = document.createElement("span"); ch.className = "chip";
    const k = document.createElement("span"); k.className = "key"; k.style.background = cssVar(`--series-${i + 1}`);
    const t = document.createElement("span"); t.textContent = nomeDe(c);
    const b = document.createElement("button"); b.textContent = "×"; b.setAttribute("aria-label", `Tirar a cor de ${nomeDe(c)}`); b.onclick = () => alterna(c);
    ch.append(k, t, b); el.append(ch);
  });
}

// ── gráfico
function faixaY(ind) {
  // por grupo, a faixa é a dos grupos do nível (as linhas ficam bem mais juntas que as cidades)
  const quem = emGrupo() ? [TOTAL, ...doNivel().map(g => g.id), ...(juntas().mostra ? [JUNTAS] : [])] : [TOTAL, ...CIDADES];
  const vs = [];
  for (const c of quem) for (const a of ANOS_DE[ind]) { const x = valor(ind, c, a).v; if (x != null) vs.push(x); }
  const lo = Math.min(...vs), hi = Math.max(...vs), pad = (hi - lo) * 0.08 || 0.1;
  return [lo - pad, hi + pad];
}
function serie(cid) {
  const ys = [], cd = [], sym = [];
  for (const a of ANOS_DE[estado.indice]) {
    const {v, n} = valor(estado.indice, cid, a);
    ys.push(v); cd.push([nomeDe(cid), fmtInt(n), n < MIN_N ? " · base pequena" : "", fmt(v), cid]); sym.push(n < MIN_N ? "circle-open" : "circle");
  }
  return {ys, cd, sym};
}
function grafico() {
  const ind = estado.indice, surf = cssVar("--surface-1"), tp = cssVar("--text-primary"), ts = cssVar("--text-secondary");
  const hover = "<b>%{customdata[3]}</b><br>%{customdata[0]} · %{x}<br>n = %{customdata[1]}%{customdata[2]}<extra></extra>";
  const traces = [], grupo = emGrupo(), j = juntas();
  const fundo = grupo ? marcadas().map(g => g.id) : CIDADES;  // em cinza: quem não tem cor
  fundo.forEach(c => {
    if (destaque().includes(c)) return;
    const s = serie(c);
    traces.push({x: ANOS_DE[ind], y: s.ys, customdata: s.cd, type: "scatter", mode: ANOS_DE[ind].length > 1 ? "lines" : "markers", marker: {color: cssVar("--context"), size: 6}, name: grupo ? "Marcadas sem cor" : "Outras cidades", legendgroup: "outras",
      showlegend: !traces.some(t => t.legendgroup === "outras"), line: {color: cssVar("--context"), width: grupo ? 2 : 1}, hovertemplate: hover, connectgaps: false});
  });
  const linha = (cid, cor) => {
    const s = serie(cid);
    return {x: ANOS_DE[ind], y: s.ys, customdata: s.cd, type: "scatter", mode: "lines+markers", name: nomeDe(cid),
      line: {color: cor, width: 2}, marker: {size: 9, color: cor, symbol: s.sym, line: {color: cor, width: 2}}, hovertemplate: hover};
  };
  traces.push(linha(TOTAL, tp));
  if (j.mostra) { const t = linha(JUNTAS, tp); t.line.dash = "dash"; traces.push(t); }
  destaque().forEach((c, i) => { if (c) traces.push(linha(c, cssVar(`--series-${i + 1}`))); });

  // rótulos no fim da linha só quando não se encostam (a legenda e a tabela cobrem o resto)
  const [y0, y1] = faixaY(ind), anots = [];
  // no celular, ou com nomes compridos de grupo, a legenda basta: sem rótulo no fim
  const estreito = grupo || document.getElementById("grafico").clientWidth < 640;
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
  el.setAttribute("aria-label", `Gráfico do ${ind} por ano (${ANOS_DE[ind].join(", ")}), ${grupo ? "por " + NIVEL_TITULO[estado.nivel].toLowerCase() : "nas 34 cidades da PLENA"}${filtroFrase(", ")}. Os valores estão na tabela abaixo.`);
  Plotly.react(el, traces, layout, {displaylogo: false, responsive: true,
    modeBarButtonsToRemove: ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d"],
    toImageButtonOptions: {filename: `${ind}_plena_34_cidades`}});
  if (!el._clique) { el.on("plotly_click", e => { const c = e.points?.[0]?.customdata?.[4]; if (c && c !== TOTAL && c !== JUNTAS) alterna(c); }); el._clique = true; }
  document.getElementById("tituloGrafico").textContent = `${ind} · ${DADOS.nomes[ind]}`;
  const so26 = DADOS.so2026.includes(ind) ? " Só 2026: medida nova, sem série pra comparar." : "";
  const cinza = grupo ? `${j.mostra ? " Tracejado: marcadas juntas." : ""} Cinza: marcadas sem cor (clique na linha da tabela pra colorir).` : " Cinza: cada cidade (clique numa pra destacar).";
  document.getElementById("subGrafico").textContent = `${estado.peso === "com" ? "Com peso" : "Sem peso"}${filtroFrase(", ")}. ${escuro() ? "Branco" : "Preto"}: total das 34 cidades.${cinza} Ponto vazado: menos de 30 respostas.${so26}`;
}

// ── tabela cidade × ano
function variacao(ind, cid, anoA, anoB) {
  const a = valor(ind, cid, anoA), b = valor(ind, cid, anoB);
  return (a.v == null || b.v == null) ? {v: null, pequena: false}
    : {v: metodo().valor(a.v, b.v), a: a.v, b: b.v, pequena: a.n < MIN_N || b.n < MIN_N};  // v já no método escolhido (cor e ordem)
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
  seletorDif();
  const ind = estado.indice, t = document.getElementById("tabela"); t.textContent = "";
  const anos = ANOS_DE[ind], ps = pares(anos), grupo = emGrupo(), j = juntas();
  // a cor das células compara com as cidades; a da variação, com tudo o que existe no mesmo nível
  const vs = []; for (const c of CIDADES) for (const a of anos) { const x = valor(ind, c, a).v; if (x != null) vs.push(x); }
  const lo = Math.min(...vs), hi = Math.max(...vs);
  const maxAbs = maxAbsVar([ind], grupo ? doNivel().map(g => g.id) : CIDADES, () => ps);
  const cidadesDe = id => id === TOTAL ? CIDADES : id === JUNTAS ? j.cidades : GRUPO[id]?.cidades;
  const cols = [{k: "cidade", t: grupo ? NIVEL_TITULO[estado.nivel] : "Cidade", txt: true},
                {k: "geo", t: grupo ? "Cidades" : GEO_TITULO[estado.geo], txt: true}, ...anos.map(a => ({k: a, t: a})),
                ...ps.map(p => ({k: `var:${p.a}:${p.b}`, t: p.t, var: true}))];
  const ordem = grupo ? estado.ordemGrupo : estado.ordem;  // por grupo, começa na ordem da lista
  const thead = t.createTHead().insertRow();
  for (const c of cols) {
    const th = document.createElement("th"); th.textContent = c.t; th.tabIndex = 0; if (c.txt) th.className = "txt"; if (c.var) { th.className = "var"; th.title = `${metodo().nome}. ${metodo().explica}`; }
    if (ordem?.col === c.k) th.setAttribute("aria-sort", ordem.dir > 0 ? "ascending" : "descending");
    const ordena = () => {
      const nova = {col: c.k, dir: ordem?.col === c.k ? -ordem.dir : (c.txt ? 1 : -1)};
      if (grupo) estado.ordemGrupo = nova; else estado.ordem = nova;
      tabela();
    };
    th.onclick = ordena; th.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ordena(); } };
    thead.append(th);
  }
  const chave = cid => {
    const k = ordem.col;
    if (k === "cidade") return nomeDe(cid);
    if (k === "geo") return grupo ? cidadesDe(cid).length : geoDe(cid) + " " + cid;
    if (k.startsWith("var:")) { const [, a, b] = k.split(":"); return variacao(ind, cid, a, b).v; } return valor(ind, cid, k).v;
  };
  const base = grupo ? marcadas().map(g => g.id) : [...CIDADES];
  const linhas = !ordem ? base : base.sort((a, b) => {
    const x = chave(a), y = chave(b);
    if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1;
    return (typeof x === "string" ? x.localeCompare(y, "pt-BR") : x - y) * ordem.dir;
  });
  const tb = t.createTBody();
  for (const cid of [TOTAL, ...(j.mostra ? [JUNTAS] : []), ...linhas]) {
    const tr = tb.insertRow(), fixa = cid === TOTAL || cid === JUNTAS; if (fixa) tr.className = "total fixa";
    const td0 = tr.insertCell(); td0.className = grupo ? "txt geo" : "txt";
    const nome = grupo ? document.createElement("div") : td0; if (grupo) td0.append(nome);
    const slot = destaque().indexOf(cid);
    if (slot >= 0 || cid === JUNTAS) { const m = document.createElement("span"); m.className = cid === JUNTAS ? "mark juntas" : "mark"; if (slot >= 0) m.style.background = cssVar(`--series-${slot + 1}`); nome.append(m); }
    nome.append(document.createTextNode(nomeDe(cid)));
    const td1 = tr.insertCell(); td1.className = "txt geo";
    const caixa = document.createElement("div"); td1.append(caixa);
    if (grupo) {
      caixa.textContent = GRUPO[cid] ? contagem(GRUPO[cid]).replace(/ cidades?$/, "") : String(cidadesDe(cid).length);
      td1.title = cidadesDe(cid).join(", ");
    } else caixa.textContent = geoDe(cid);
    for (const a of anos) {
      const {v, n, k} = valor(ind, cid, a), td = tr.insertCell();
      if (cid === TOTAL) { td.textContent = fmt(v); td.title = `n = ${fmtInt(n)}`; continue; }
      celula(td, v, n, lo, hi);
      if (grupo && k < cidadesDe(cid).length) td.title += ` · resposta em ${k} de ${cidadesDe(cid).length} cidades`;
    }
    for (const p of ps) pintaVar(tr.insertCell(), variacao(ind, cid, p.a, p.b), maxAbs);
    if (!fixa) { tr.tabIndex = 0; tr.onclick = () => alterna(cid); tr.onkeydown = e => { if (e.key === "Enter") alterna(cid); }; }
  }
  if (grupo && !linhas.length) { const td = tb.insertRow().insertCell(); td.colSpan = cols.length; td.className = "vazio"; td.textContent = "Marque uma ou mais opções acima pra comparar com o Total."; }
  const por = {cidade: "cidade", un: "unidade de negócio", re: "regional"}[estado.nivel];
  document.getElementById("tituloTabela").textContent = `${ind} por ${por} e ano · ${estado.peso === "com" ? "com peso" : "sem peso"}${filtroFrase()}` + (ps.length ? ` · ${metodo().titulo}` : " · um ano só, sem variação");
  document.getElementById("dicaTabela").textContent = (grupo ? "Clique numa linha pra dar ou tirar a cor no gráfico." : "Clique numa cidade pra destacar no gráfico.") + " Clique no título de uma coluna pra ordenar.";
  pintaEscala(document.getElementById("escala1"), lo, hi);
}

// ── tabela uma cidade × todos os índices
function tabelaCidade() {
  seletorDif();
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
  const g = GRUPO[cid];
  document.getElementById("subCidade").textContent = `${nomeDe(cid)}${g ? ` (${contagem(g)})` : ""} · ${estado.peso === "com" ? "com peso" : "sem peso"}${filtroFrase()}${estado.dif === "pontos" ? "" : ` · ${metodo().titulo}`}. A cor compara os índices ${g || cid === TOTAL ? "deste grupo" : "desta cidade"} entre si.`;
  pintaEscala(document.getElementById("escala2"), lo, hi);
}

// ── CSV (ponto e vírgula e vírgula decimal, pra abrir direto no Excel em português)
function baixa(linhas, arquivo) {
  const blob = new Blob(["﻿" + linhas.join("\r\n")], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = arquivo;
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const aspas = x => `"${String(x).replace(/"/g, '""')}"`;
// por grupo: baixa o que está escolhido (Total, juntas e marcadas), em todos os índices
function csvSubtotais(num) {
  const j = juntas();
  const quem = [[TOTAL, "Total", CIDADES], ...(j.mostra ? [[JUNTAS, "Marcadas juntas", j.cidades]] : []),
                ...marcadas().map(g => [g.id, NIVEL_TITULO[g.nivel], g.cidades])];
  const linhas = [["filtro", "indice", "nome_indice", "recorte", "nome", "n_cidades", "cidades", "ano", "media_com_peso", "media_sem_peso", "n", "base_pequena"].join(";")];
  for (const ind of DADOS.indices) for (const [id, recorte, cidades] of quem) for (const ano of ANOS_DE[ind]) {
    const c = IDX[ind][id]?.[ano]; if (!c) continue;
    linhas.push([estado.filtro, ind, DADOS.nomes[ind], recorte, nomeDe(id), cidades.length, cidades.join(", "), ano, num(c.com), num(c.sem), c.n, c.n < MIN_N ? "sim" : "nao"].map(aspas).join(";"));
  }
  baixa(linhas, `indices_plena_subtotais${estado.filtro === "todos" ? "" : "_filtro_" + estado.filtro}.csv`);
}
document.getElementById("btnCsv").onclick = () => {
  const num = v => v == null ? "" : String(v).replace(".", ",");
  if (emGrupo()) return csvSubtotais(num);
  const linhas = [["filtro", "indice", "nome_indice", "cidade", "uf", "unidade_negocio", "regional", "ano", "media_com_peso", "media_sem_peso", "n", "base_pequena"].join(";")];
  for (const l of DADOS.linhas) if (l.filtro === estado.filtro) linhas.push([l.filtro, l.indice, DADOS.nomes[l.indice], l.cidade, l.uf, DADOS.geo[l.cidade]?.un ?? "", DADOS.geo[l.cidade]?.regional ?? "", l.ano, num(l.com_peso), num(l.sem_peso), l.n, l.n < MIN_N ? "sim" : "nao"].map(x => `"${String(x).replace(/"/g, '""')}"`).join(";"));
  baixa(linhas, `indices_plena_34_cidades${estado.filtro === "todos" ? "" : "_filtro_" + estado.filtro}.csv`);
};

// ── notas
const pctImp = a => { const [imp, tot] = DADOS.iacomImputado[estado.filtro][a]; return tot ? Math.round(100 * imp / tot) + "%" : "–"; };
const notas = () => [
  ["Filtro por pergunta (opcional): ", `escolha uma pergunta do questionário (${DADOS.filtros.map(p => p.titulo).join("; ")}) e uma resposta dela; vale uma pergunta de cada vez. A conta é a mesma, só com quem deu aquela resposta; o peso de cada pessoa continua sendo o da amostra inteira (não é recalculado pro grupo). Os grupos podem ser pequenos, e há perguntas feitas só a parte dos entrevistados (a P13 só a quem usa água encanada), então algum índice ou cidade pode ficar sem resposta no grupo; nesse caso o painel avisa. Comparar grupos mostra diferença, não causa. Ao trocar o filtro, o gráfico, as tabelas, os subtotais, o CSV e as outras abas passam a usar só esse grupo.`],
  ["O que entra: ", "operação PLENA, 34 cidades com entrevistas nos cinco anos (2022 a 2026). Os nomes das cidades foram comparados sem acento e sem diferença de maiúscula, porque o banco escreve, por exemplo, “Rio De Janeiro” em 2023–2024 e “Rio de Janeiro” nos outros anos."],
  ["Cálculo: ", "a mesma função da aba Índices do app (compute_index_trend), no banco df_completo_2026.parquet (md5 " + DADOS.md5 + "). O IAG é a média da P46; os outros usam a coluna de média do próprio índice. ISDE, ICCE e ICTE não estão no app: usam a mesma conta (média ponderada pelo PESO de quem respondeu)."],
  ["Com peso e sem peso: ", "dentro de cada cidade e ano, todas as entrevistas têm o mesmo PESO, então o valor de cada cidade é igual com e sem peso. O botão só muda os números que juntam mais de uma cidade (o Total e os subtotais), porque misturam cidades com pesos diferentes."],
  ["Total das 34 cidades: ", "todas as entrevistas dessas cidades juntas. Não é a média simples das 34 cidades."],
  ["Unidade de negócio e Regional (subtotais): ", "juntam todas as entrevistas das cidades do grupo, com a mesma conta do Total. Não é a média das médias das cidades. Entram só as 34 cidades do painel: “5 de 22” quer dizer que o grupo tem 22 cidades na lista da empresa e 5 delas estão aqui. Ficam de fora, por não terem cidade entre as 34: " + DADOS.gruposFora.join(", ") + ". Sem peso, um subtotal também muda quando muda a quantidade de entrevistas em cada cidade."],
  ["Base pequena (*): ", "menos de 30 respostas naquela cidade (ou grupo) e ano. O valor aparece, mas muda muito com poucas pessoas. No gráfico o ponto fica vazado e na tabela a célula fica mais clara. O n de cada célula aparece ao passar o mouse."],
  ["IACOM em 2025: ", "pela regra do app, quem não teve contato com a comunicação da empresa entra no IACOM com nota 3. A parte das entrevistas que entra assim muda muito de um ano pro outro: " + ANOS.map(a => a + ": " + pctImp(a)).join(", ") + ". Em 2025 a maioria entra como 3, então o IACOM de 2025 fica puxado pra 3. Compare 2025 com os outros anos com cuidado."],
  ["Diferença entre os anos: ", "o botão “Diferença em”, acima das tabelas, escolhe o que aparece. Ex.: de 3,65 pra 3,80. Ponto da escala (abre assim): +0,15. Pontos percentuais da escala (nota 1 = 0%, nota 5 = 100%, então 1 ponto = 25 p.p.): +0,15 × 25 = +3,75, aparece +3,8 p.p.; não é % de pessoas (não é top-2 box). Variação relativa: +0,15 ÷ 3,65 = +4,1%; ela depende de onde a conta começa (aqui, do zero) e pode pôr as cidades em outra ordem. Ao passar o mouse na célula aparecem os três. As notas, o gráfico e o CSV não mudam. A conta é feita antes de arredondar, por isso pode diferir um pouco da conta feita com os números da tela. Há uma coluna pra cada par de anos seguidos e uma pro período todo. Verde = subiu, laranja = caiu; quanto mais forte a cor, maior a mudança no método escolhido. Com * (e sem cor) quando um dos dois anos tem base pequena. Explicação com desenhos na aba “Entenda a variação”."],
  ["ISDE: ", "P23 do banco (satisfação com o destino do esgoto, de 1 a 5). A coluna de média veio vazia em 2026, mas a resposta existe; em 2026 a média foi montada da resposta (Totalmente insatisfeito = 1 … Totalmente satisfeito = 5). Em 2022 e 2023 o arquivo tem cerca de 1.700 entrevistas (de 93 mil, todas as operações) em que a resposta e a média não batem; usamos a média do banco, como o app."],
  ["ICCE e ICTE: ", "só 2026. A pergunta de confiança na coleta e no tratamento de 2022 a 2025 (P26 e P26.1) nunca foi feita na PLENA, só em PPPs e no Crato, e em 2026 não tem resposta nem no arquivo original. Em 2026 a confiança existe como o indicador IMCE/IMCT do banco: a média de 3 frases de concordância (coleta: a coleta funciona na minha casa, a empresa faz manutenção na rede, a empresa tem cuidado com a coleta; tratamento: confio que o esgoto é tratado, a cidade tem estrutura pra tratar, o tratamento limpa o esgoto). Recalculada por pessoa, cai na faixa do indicador do banco em 100% das entrevistas."],
  ["Gerado em: ", DADOS.geradoEm + ", com tools/painel_indices/calcular.py e montar_html.py."]
];
const ul = document.getElementById("listaNotas");
function escreveNotas() {
  ul.textContent = "";
  for (const [b, t] of notas()) { const li = document.createElement("li"); const s = document.createElement("b"); s.textContent = b; li.append(s, document.createTextNode(t)); ul.append(li); }
}

// o que aparece em cada modo, e a linha "juntas" refeita a partir do que está marcado
function modo() {
  const grupo = emGrupo(), j = juntas();
  document.getElementById("caixaDestaque").hidden = grupo;
  document.getElementById("caixaGeo").hidden = grupo;
  document.getElementById("cardEscolha").hidden = !grupo;
  document.getElementById("btnCsv").textContent = grupo ? "Baixar os subtotais (CSV)" : "Baixar todos os valores (CSV)";
  document.getElementById("notaJuntas").textContent = j.aviso;
  if (j.mostra) somaGrupo(JUNTAS, j.cidades);
}
function tudo() { modo(); grafico(); chips(); tabela(); tabelaCidade(); escreveNotas(); }
tudo();
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", tudo);

// ── abas. O endereço terminado em #variacao ou #calculo abre direto na aba (dá pra mandar o link pronto)
const ABAS = [...document.querySelectorAll('.abas [role="tab"]')];
function mostraAba(nome) {
  const alvo = ABAS.find(b => b.dataset.aba === nome) || ABAS[0];
  const painel = document.getElementById("sec-painel"), estavaEscondido = painel.hidden;
  for (const b of ABAS) {
    const sel = b === alvo; b.setAttribute("aria-selected", sel); b.tabIndex = sel ? 0 : -1;
    document.getElementById(b.getAttribute("aria-controls")).hidden = !sel;
  }
  // escondido, o gráfico mede largura zero: redesenha quando o painel volta a aparecer
  if (estavaEscondido && !painel.hidden) { grafico(); Plotly.Plots.resize("grafico"); }
}
ABAS.forEach((b, i) => {
  b.onclick = () => {
    mostraAba(b.dataset.aba);
    history.replaceState(null, "", b.dataset.aba === "painel" ? location.pathname + location.search : "#" + b.dataset.aba);
  };
  b.onkeydown = e => {
    const passo = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!passo) return;
    e.preventDefault();
    const outra = ABAS[(i + passo + ABAS.length) % ABAS.length]; outra.click(); outra.focus();
  };
});
window.addEventListener("hashchange", () => mostraAba(location.hash.slice(1)));
mostraAba(location.hash.slice(1));
</script>
</body>
</html>
"""

aba_variacao = (AQUI / "aba_variacao.html").read_text(encoding="utf-8")
aba_calculo = (AQUI / "aba_calculo.html").read_text(encoding="utf-8")
html = HTML.replace("__ABA_VARIACAO__", aba_variacao).replace("__ABA_CALCULO__", aba_calculo).replace("__PLOTLY__", po.get_plotlyjs()).replace("__DADOS__", json.dumps(dados, ensure_ascii=False))
saida = AQUI / "indices_plena_34_cidades.html"
saida.write_text(html, encoding="utf-8")
print(f"{len(html) / 1e6:.1f} MB ->", saida)
