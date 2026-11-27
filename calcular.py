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
"""
from __future__ import annotations

import argparse
import hashlib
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

from crosstab_engine import get_weights  # noqa: E402
from indices import compute_index_trend, indicator_media_map  # noqa: E402
from metadata import classify_columns, load_parquet_with_labels  # noqa: E402

ANOS = ["2022", "2023", "2024", "2025", "2026"]
INDICES_APP = ["IAG", "IQPA", "ICA", "IFA", "IAC", "IACOM", "IAA", "IMC", "IMRU", "IMRS", "IM"]
TOTAL = "Total das 34 cidades"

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

    def guarda(ind, nome, uf, por_ano_com, por_ano_sem):
        for a in ANOS:
            if a not in por_ano_com.index or por_ano_com.loc[a, "n"] == 0:
                continue
            mc, ms = por_ano_com.loc[a, "media"], por_ano_sem.loc[a, "media"]
            linhas.append({"indice": ind, "cidade": nome, "uf": uf, "ano": a, "n": int(por_ano_com.loc[a, "n"]),
                           "com_peso": None if pd.isna(mc) else round(float(mc), 4),
                           "sem_peso": None if pd.isna(ms) else round(float(ms), 4)})

    def calcula(mascara: pd.Series, nome: str, uf: str) -> None:
        sub = d[mascara]
        for ind in INDICES_APP:
            col = imm[ind]
            tc = compute_index_trend(sub, meta, col, "ANO", w_com[mascara])
            ts = compute_index_trend(sub, meta, col, "ANO", w_sem[mascara])
            tc.index, ts.index = tc.index.map(str), ts.index.map(str)
            guarda(ind, nome, uf, tc, ts)
        for ind, v in novos.items():
            guarda(ind, nome, uf, media_por_ano(v[mascara], w_com[mascara], ano[mascara]),
                   media_por_ano(v[mascara], w_sem[mascara], ano[mascara]))

    calcula(plena & cid.isin(cidades), TOTAL, "")
    for c in cidades:
        calcula(plena & (cid == c), nome_de[c], uf_de[c])

    # IACOM: quantos entram com nota 3 (não tiveram contato com a comunicação), por ano
    imputado = {}
    for a in ANOS:
        m = plena & cid.isin(cidades) & (ano == a)
        imputado[a] = [int(d.loc[m, "IACOM_media"].isna().sum()), int(m.sum())]

    md5 = hashlib.md5(open(args.banco, "rb").read()).hexdigest()
    saida = AQUI / "dados.json"
    json.dump({"linhas": linhas, "anos": ANOS, "md5": md5, "iacom_imputado": imputado,
               "indices_historicos": INDICES_APP + ["ISDE"], "indices_2026": ["ICCE", "ICTE"]},
              open(saida, "w", encoding="utf-8"), ensure_ascii=False)

    tot = pd.DataFrame(linhas)
    tot = tot[tot.cidade == TOTAL].pivot(index="indice", columns="ano", values="com_peso")
    print(tot.round(2).to_string())
    print("gravado:", saida, "| banco md5", md5)


if __name__ == "__main__":
    main()
