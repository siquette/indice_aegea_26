"""
calcular.py — números do painel "Índices PLENA, 34 cidades" (passo 1 de 2).

Lê o banco do app e grava `dados.json`, que o `montar_html.py` (passo 2)
transforma no HTML. Fica em `tools/painel_indices/` dentro do repositório
e usa as MESMAS funções do app (metadata, crosstab_engine, indices), pra o
número do painel ser o número do app.

Rodar (na pasta do repositório, no ambiente conda do app):
    python tools/painel_indices/calcular.py
    python tools/painel_indices/montar_html.py
Banco em outro lugar:  python tools/painel_indices/calcular.py --banco CAMINHO.parquet

O QUE ENTRA
-----------
- Operação PLENA, só as cidades com entrevista nos 5 anos (2022-2026): 34
  no banco de 25/11. Cidade comparada sem acento e sem maiúscula.
- Os 11 índices de sempre, com `compute_index_trend` (a conta da aba
  Índices, com a regra do IACOM).
- Pedido do Ro (26/11), conferido no banco antes de entrar:
  - ISDE = P23 (satisfação com o destino do esgoto, 1 a 5). A P23_media
    veio vazia em 2026, mas a resposta existe; em 2026 a média é montada
    da resposta (Totalmente insatisfeito = 1 ... Totalmente satisfeito = 5).
    2022-2025 usam a P23_media do banco, como o app.
  - ICCE (confiança na COLETA de esgoto) e ICTE (no TRATAMENTO): só 2026.
    A P26/P26.1 de 2022-2025 nunca foi feita na PLENA (só em PPPs e
    CRATO), e em 2026 não tem resposta nem no arquivo original. O que
    existe em 2026 é o indicador IMCE/IMCT do banco, a média de 3 frases
    de concordância (coleta: N26_085, N26_176, N26_177; tratamento:
    N26_178, N26_179, N26_180). Recalculado por pessoa, cai na faixa do
    indicador do banco em 100% das entrevistas. Bloco separado, sem
    variação (um ano só).

SUBTOTAIS (30/11)
-----------------
Cada linha leva também as somas que formam a média, só de quem tem nota:
`soma_nota`, `soma_peso` e `soma_nota_peso`. Com elas a página junta
qualquer grupo de cidades sem ver resposta individual:
    com peso = Σ soma_nota_peso / Σ soma_peso
    sem peso = Σ soma_nota / Σ n
Tirar a média das médias das cidades daria outro número. Antes de gravar,
o script confere as somas contra a conta do app e o Total das cidades; se
não bater, ele para e não grava o dados.json.

CÓDIGO NA PÁGINA (30/11)
------------------------
A aba "Como é calculado" mostra o código da conta. Ele é lido aqui, das
funções que acabaram de calcular, sem comentários nem docstrings (que têm
anotações internas). Assim a página nunca mostra um código e usa outro.

FILTRO DA P2.1 (07/12)
----------------------
Filtro opcional "Utiliza água encanada do sistema de abastecimento da cidade (P2.1)", coluna
`UTILIZA_AGUA_ENCANADA` (SIM / NÃO). A página não guarda resposta por resposta, só somas; por isso o
script roda a MESMA conta 3 vezes (todos, só SIM, só NÃO) e cada linha do dados.json leva o campo
`filtro`. "todos" é idêntico ao que já estava publicado. O peso de cada pessoa é o da amostra inteira
(não é recalibrado pro subgrupo). O grupo NÃO é pequeno (558 a 1.378 respostas por ano nas 34 cidades;
a maioria das combinações cidade x ano tem menos de 30): a página sinaliza base pequena como sempre.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import sys
import unicodedata
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent.parent
sys.path.insert(0, str(REPO))
warnings.filterwarnings("ignore", category=FutureWarning)

import indices  # noqa: E402
from crosstab_engine import get_weights  # noqa: E402
from indices import compute_index_trend, indicator_media_map, media_values  # noqa: E402
from metadata import classify_columns, load_parquet_with_labels  # noqa: E402

ANOS = ["2022", "2023", "2024", "2025", "2026"]
INDICES_APP = ["IAG", "IQPA", "ICA", "IFA", "IAC", "IACOM", "IAA", "IMC", "IMRU", "IMRS", "IM"]
TOTAL = "Total das 34 cidades"
# Filtro opcional da página: a pergunta "Utiliza água encanada do sistema de abastecimento da cidade (P2.1)".
# "todos" = sem filtro (os números de sempre). Cada opção vira um conjunto próprio de somas.
COLUNA_AGUA = "UTILIZA_AGUA_ENCANADA"
FILTROS_AGUA = {"todos": None, "sim": "SIM", "nao": "NÃO"}

# P23 em texto -> nota (pra montar a média de 2026, que veio vazia)
P23_NOTA = {"TOTALMENTE INSATISFEITO": 1, "INSATISFEITO": 2, "NEM SATISFEITO / NEM INSATISFEITO": 3,
            "SATISFEITO": 4, "TOTALMENTE SATISFEITO": 5}
ITENS_COLETA_2026 = ["N26_085_media", "N26_176_media", "N26_177_media"]
ITENS_TRATAMENTO_2026 = ["N26_178_media", "N26_179_media", "N26_180_media"]


def nt(s: str) -> str:
    """Sem acento e em maiúscula: 'Rio De Janeiro' e 'Rio de Janeiro' viram a mesma cidade."""
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).upper().strip()


def indices_novos(d: pd.DataFrame) -> dict[str, pd.Series]:
    """Valor de cada pessoa nos índices que não estão no app (vazio = não entra na média)."""
    ano = d["ANO"].astype(str)
    isde = pd.to_numeric(d["P23_media"], errors="coerce")
    de_texto = d["P23"].astype(str).str.upper().map(P23_NOTA)
    isde = isde.where(ano != "2026", de_texto)  # só 2026 vem da resposta; o resto, do banco
    eh_2026 = ano == "2026"
    return {
        "ISDE": isde,
        "ICCE": d[ITENS_COLETA_2026].apply(pd.to_numeric, errors="coerce").mean(axis=1, skipna=False).where(eh_2026),
        "ICTE": d[ITENS_TRATAMENTO_2026].apply(pd.to_numeric, errors="coerce").mean(axis=1, skipna=False).where(eh_2026),
    }


def media_por_ano(valores: pd.Series, pesos: pd.Series, ano: pd.Series) -> pd.DataFrame:
    """Média ponderada e n por ano -- a mesma conta de compute_index_trend (n = quem tem valor)."""
    ok = valores.notna()
    g = pd.DataFrame({"x": valores[ok] * pesos[ok], "w": pesos[ok], "ano": ano[ok]}).groupby("ano")
    return pd.DataFrame({"media": g["x"].sum() / g["w"].sum(), "n": g.size()})


def somas_por_ano(valores: pd.Series, pesos: pd.Series, ano: pd.Series) -> pd.DataFrame:
    """Os ingredientes da média, por ano, só de quem tem nota: somas que podem ser juntadas entre cidades."""
    ok = valores.notna()
    g = pd.DataFrame({"soma_nota": valores[ok], "soma_peso": pesos[ok],
                      "soma_nota_peso": valores[ok] * pesos[ok], "ano": ano[ok]}).groupby("ano")
    somas = g[["soma_nota", "soma_peso", "soma_nota_peso"]].sum()
    somas["n"] = g.size()
    return somas


def perto(a: float, b: float) -> bool:
    """Iguais a menos do erro de arredondamento do computador."""
    return bool(np.isclose(a, b, rtol=1e-9, atol=1e-9))


def confere_total(linhas: list[dict]) -> int:
    """
    As cidades somadas têm que reproduzir o Total (n, somas e, portanto, as médias), em cada filtro.
    É a prova de que um subtotal montado na página segue a mesma conta do Total.
    Também confere o filtro da P2.1: quem disse SIM mais quem disse NÃO não pode passar de "todos"
    (e dá exatamente "todos" quando ninguém deixou a P2.1 em branco nas 34 cidades).
    """
    t = pd.DataFrame(linhas)
    campos = ["n", "soma_nota", "soma_peso", "soma_nota_peso"]
    chave = ["filtro", "indice", "ano"]
    total = t[t.cidade == TOTAL].set_index(chave)[campos].sort_index()
    junto = t[t.cidade != TOTAL].groupby(chave)[campos].sum().sort_index()
    if not total.index.equals(junto.index):
        raise SystemExit("ERRO: o Total e as cidades não têm os mesmos filtros/índices/anos. Nada foi gravado.")
    ruim = ~np.isclose(total.to_numpy(float), junto.to_numpy(float), rtol=1e-9, atol=1e-9)
    if ruim.any():
        quais = total.index[ruim.any(axis=1)].tolist()[:5]
        raise SystemExit(f"ERRO: cidades somadas não batem com o Total em {quais}. Nada foi gravado.")
    # SIM + NÃO contra "todos", no Total (quem não tem linha em um filtro conta como zero)
    por = {f: total.xs(f, level="filtro") for f in FILTROS_AGUA}
    soma = por["sim"].reindex(por["todos"].index, fill_value=0) + por["nao"].reindex(por["todos"].index, fill_value=0)
    if (soma.to_numpy(float) > por["todos"].to_numpy(float) * (1 + 1e-9) + 1e-9).any():
        raise SystemExit("ERRO: SIM + NÃO passa de 'todos' no Total. Nada foi gravado.")
    sobra = por["todos"]["n"] - soma["n"]
    print(f"P2.1: SIM + NÃO = todos em {int((sobra == 0).sum())} de {len(sobra)} combinações de índice e ano "
          f"(diferença = respostas em branco na P2.1; máxima {int(sobra.max())})")
    return len(total)


def codigo_sem_comentarios(funcao) -> str:
    """O código de uma função como está no arquivo, sem comentários (o ast os descarta) nem docstring."""
    no = ast.parse(inspect.getsource(funcao)).body[0]
    corpo = no.body
    if isinstance(corpo[0], ast.Expr) and isinstance(corpo[0].value, ast.Constant) and isinstance(corpo[0].value.value, str):
        no.body = corpo[1:]
    return ast.unparse(no)


def codigo_da_conta() -> list[dict[str, str]]:
    """Trechos que a aba "Como é calculado" mostra, na ordem em que a conta acontece."""
    def peca(titulo: str, arquivo: str, constantes: dict, *funcoes) -> dict[str, str]:
        partes = [f"{nome} = {valor!r}" for nome, valor in constantes.items()]
        partes = ["\n".join(partes)] if partes else []
        return {"titulo": titulo, "arquivo": arquivo,
                "texto": "\n\n".join(partes + [codigo_sem_comentarios(f) for f in funcoes])}

    return [
        peca("Peso de cada entrevista", "crosstab_engine.py", {}, get_weights),
        peca("Nota de cada pessoa (e a regra do IACOM)", "indices.py",
             {"_MEDIA_ALIASES": indices._MEDIA_ALIASES, "_NEUTRAL_IMPUTATION": indices._NEUTRAL_IMPUTATION},
             indices._media_values),
        peca("Média do índice por ano", "indices.py", {}, compute_index_trend),
        peca("ISDE, ICCE e ICTE", "calcular.py",
             {"P23_NOTA": P23_NOTA, "ITENS_COLETA_2026": ITENS_COLETA_2026, "ITENS_TRATAMENTO_2026": ITENS_TRATAMENTO_2026},
             indices_novos),
        peca("Somas usadas nos subtotais", "calcular.py", {}, somas_por_ano),
    ]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--banco", default=str(REPO / "data" / "processed" / "df_completo_2026.parquet"))
    args = ap.parse_args()

    d, rot, cod = load_parquet_with_labels(args.banco)
    meta = classify_columns(d, rot, cod)
    imm = indicator_media_map(meta)
    w_com, w_sem = get_weights(d, meta, use_weighting=True), get_weights(d, meta, use_weighting=False)

    plena = d["OPERACAO"].astype(str) == "PLENA"
    cid = d["CIDADES"].astype(str).map(nt)
    ano = d["ANO"].astype(str)
    tab = pd.crosstab(cid[plena], ano[plena])
    cidades = sorted(tab.index[(tab[ANOS] > 0).all(axis=1)])
    print(len(cidades), "cidades PLENA nos 5 anos")

    def nome_bonito(chave: str) -> str:
        """Grafia mais usada, com preposição minúscula: 'Duque De Caxias' -> 'Duque de Caxias'."""
        nome = f" {d.loc[plena & (cid == chave), 'CIDADES'].astype(str).value_counts().index[0]} "
        for p in ["De", "Do", "Da", "Dos", "Das", "E"]:
            nome = nome.replace(f" {p} ", f" {p.lower()} ")
        return nome.strip()

    uf_de = {c: d.loc[plena & (cid == c), "UF"].astype(str).value_counts().index[0] for c in cidades}
    nome_de = {c: nome_bonito(c) for c in cidades}
    novos = indices_novos(d)

    linhas: list[dict] = []

    def guarda(filtro, ind, nome, uf, por_ano_com, por_ano_sem, somas_com):
        for a in ANOS:
            if a not in por_ano_com.index or por_ano_com.loc[a, "n"] == 0:
                continue
            mc, ms = por_ano_com.loc[a, "media"], por_ano_sem.loc[a, "media"]
            s = somas_com.loc[a]
            # As somas têm que dar exatamente a média (e o n) que o app calculou
            if not (int(s["n"]) == int(por_ano_com.loc[a, "n"])
                    and perto(s["soma_nota_peso"] / s["soma_peso"], mc)
                    and perto(s["soma_nota"] / s["n"], ms)):
                raise SystemExit(f"ERRO: somas não batem com o app em {filtro} | {ind} | {nome} | {a}. Nada foi gravado.")
            linhas.append({"filtro": filtro, "indice": ind, "cidade": nome, "uf": uf, "ano": a, "n": int(por_ano_com.loc[a, "n"]),
                           "com_peso": None if pd.isna(mc) else round(float(mc), 4),
                           "sem_peso": None if pd.isna(ms) else round(float(ms), 4),
                           # sem arredondar pra 4 casas: o subtotal é arredondado só no fim, na página
                           **{c: float(f"{s[c]:.12g}") for c in ("soma_nota", "soma_peso", "soma_nota_peso")}})

    def calcula(filtro: str, mascara: pd.Series, nome: str, uf: str) -> None:
        if not mascara.any():  # filtro sem nenhuma entrevista neste recorte
            return
        sub = d[mascara]
        for ind in INDICES_APP:
            col = imm[ind]
            tc = compute_index_trend(sub, meta, col, "ANO", w_com[mascara])
            ts = compute_index_trend(sub, meta, col, "ANO", w_sem[mascara])
            tc.index, ts.index = tc.index.map(str), ts.index.map(str)
            # media_values é a leitura de nota do próprio app (com a regra do IACOM)
            guarda(filtro, ind, nome, uf, tc, ts, somas_por_ano(media_values(sub, col), w_com[mascara], ano[mascara]))
        for ind, v in novos.items():
            guarda(filtro, ind, nome, uf, media_por_ano(v[mascara], w_com[mascara], ano[mascara]),
                   media_por_ano(v[mascara], w_sem[mascara], ano[mascara]),
                   somas_por_ano(v[mascara], w_com[mascara], ano[mascara]))

    # Filtro da P2.1: a mesma conta, só com quem respondeu SIM (ou NÃO). O peso de cada pessoa é o de
    # sempre (o da amostra inteira); o que muda é quem entra na soma.
    agua = d[COLUNA_AGUA].astype(str)
    base34 = plena & cid.isin(cidades)
    print("P2.1 nas 34 cidades:", agua[base34].value_counts().to_dict())
    for filtro, resposta in FILTROS_AGUA.items():
        quem = base34 if resposta is None else base34 & (agua == resposta)
        calcula(filtro, quem, TOTAL, "")
        for c in cidades:
            calcula(filtro, quem & (cid == c), nome_de[c], uf_de[c])

    # IACOM: quantos entram com nota 3 (não tiveram contato com a comunicação), por ano
    imputado = {}
    for filtro, resposta in FILTROS_AGUA.items():
        quem = base34 if resposta is None else base34 & (agua == resposta)
        imputado[filtro] = {}
        for a in ANOS:
            m = quem & (ano == a)
            imputado[filtro][a] = [int(d.loc[m, "IACOM_media"].isna().sum()), int(m.sum())]

    n_conf = confere_total(linhas)
    print(f"conferência: {len(linhas)} linhas batem com o app; "
          f"cidades somadas = Total em {n_conf} combinações de índice e ano")

    md5 = hashlib.md5(open(args.banco, "rb").read()).hexdigest()
    saida = AQUI / "dados.json"
    json.dump({"linhas": linhas, "anos": ANOS, "md5": md5, "iacom_imputado": imputado,
               "indices_historicos": INDICES_APP + ["ISDE"], "indices_2026": ["ICCE", "ICTE"], "codigo": codigo_da_conta()},
              open(saida, "w", encoding="utf-8"), ensure_ascii=False)

    tot = pd.DataFrame(linhas)
    tot = tot[(tot.cidade == TOTAL) & (tot.filtro == "todos")].pivot(index="indice", columns="ano", values="com_peso")
    print(tot.round(2).to_string())
    print("gravado:", saida, "| banco md5", md5)


if __name__ == "__main__":
    main()
