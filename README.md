# Painel "Índices PLENA, 34 cidades"

Um HTML de um arquivo só, que abre em qualquer navegador, sem internet e sem
Python. Mostra a média de cada índice (escala de 1 a 5) por cidade e ano nas
34 cidades da operação PLENA presentes de 2022 a 2026, com a variação entre
os anos.

## Como gerar de novo

No Anaconda Prompt, com o ambiente do app ativado, na pasta do repositório:

```
python tools/painel_indices/calcular.py
python tools/painel_indices/montar_html.py
```

1. `calcular.py` lê o banco do app (`data/processed/df_completo_2026.parquet`)
   e grava `dados.json`, com as mesmas funções do app.
   Outro banco: `--banco CAMINHO.parquet`.
2. `montar_html.py` lê o `dados.json` e grava
   `indices_plena_34_cidades.html`, aqui nesta mesma pasta.

Pra mandar pra alguém, basta o `.html`.

## Unidade de negócio e Regional

Vêm do `cidades_unidades.csv`, nesta pasta (separado por `;`). Se mudar a
divisão, edite o CSV (no Excel, salve como **CSV UTF-8**) e rode só o
`montar_html.py`. Ele para com erro se uma cidade do painel não estiver na
lista. Na tabela, o botão "Ao lado da cidade" troca entre UF, Unidade e
Regional; o CSV baixado pela página traz as três.

## O que entra

- **Os 11 índices do app** (IAG, IQPA, ICA, IFA, IAC, IACOM, IAA, IMC, IMRU,
  IMRS, IM), com a conta da aba Índices.
- **ISDE:** P23, satisfação com o destino do esgoto, de 2022 a 2026. Em 2026 a
  coluna de média veio vazia, então a média é montada a partir da resposta.
- **ICCE e ICTE**, confiança na coleta e no tratamento de esgoto, **só em
  2026**. São o IMCE e o IMCT do banco: cada um é a média de 3 frases de
  concordância. A P26/P26.1 de 2022–2025 nunca foi feita na PLENA.
- **Variação** em pontos da escala (não em ponto percentual): uma coluna por
  par de anos seguidos e uma pro período todo. Verde quando subiu, laranja
  quando caiu.

Os detalhes e o porquê de cada escolha estão no começo de `calcular.py` e
nas notas do próprio painel.
