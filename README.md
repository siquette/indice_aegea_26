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

## Subtotais: "Ver por" Cidade, Unidade ou Regional

Em **Unidade** ou **Regional** o analista marca uma ou várias opções. Cada uma
aparece no gráfico e na tabela, junto do Total das 34; com duas ou mais, entra
também a linha "Marcadas juntas" (cidade repetida conta uma vez). O terceiro
quadro e o CSV também funcionam por grupo.

- **A conta:** o `calcular.py` grava, em cada linha, as somas que formam a
  média. A página junta as somas das cidades (com peso: Σ nota×peso ÷ Σ peso;
  sem peso: Σ nota ÷ n). Nunca é a média das médias.
- **Só as 34 cidades.** "5 de 22" quer dizer que o grupo tem 22 cidades na
  lista e 5 estão no painel.
- **Trava:** antes de gravar o `dados.json`, o `calcular.py` confere as somas
  contra a conta do app e confere se as cidades somadas dão o Total. Se não
  bater, ele para.
- Um `dados.json` antigo, sem as somas, faz o `montar_html.py` parar com aviso.

## "Diferença em": como ver a diferença entre os anos

Seletor acima das duas tabelas (um muda o outro). Muda só as colunas de
diferença; notas, gráfico e CSV ficam iguais.

| Método | Conta (de `a` para `b`) | Ex.: 3,73 para 3,00 |
|---|---|---|
| Ponto da escala (abre assim) | `b - a` | −0,73 |
| Pontos percentuais | `(b - a) × 25` | −18,3 p.p. |
| Variação relativa | `(b - a) ÷ a` | −19,6% |

- Cada analista e cliente está acostumado com um método; quem lê escolhe.
- Ao passar o mouse na célula aparecem os três.
- Cor e ordenação das colunas de diferença seguem o método escolhido.
- p.p. é "da escala" (nota 1 = 0%, nota 5 = 100%), não % de pessoas.
- A relativa conta a partir do zero, numa escala que começa em 1. Ela pode
  mudar quem caiu mais (a página avisa).

## Aba "Entenda a variação"

Explica, com desenhos e com os dados do próprio painel, três jeitos de medir
uma mudança: pontos da escala, pontos percentuais (p.p.) da escala e variação
relativa. O conteúdo está em `aba_variacao.html`, que precisa ficar na mesma
pasta do `montar_html.py`. Pra mudar texto ou desenho, edite esse arquivo e
rode só o `montar_html.py`. O endereço terminado em `#variacao` abre direto
na aba.

## Aba "Como é calculado"

Pra quem quer conferir a conta. O conteúdo está em `aba_calculo.html`, na mesma
pasta. O endereço terminado em `#calculo` abre direto na aba.

1. **Fórmulas.**
2. **A nota do índice:** a fração com as somas (índice, cidade, unidade,
   regional ou Total; ano; peso) e, nos grupos, cidade por cidade.
3. **A diferença entre os anos:** os três métodos, cada um com a conta e a
   linha de código.
4. **Código** (blocos recolhidos).

- O código **não é copiado à mão**. O JavaScript é o texto das funções que a
  própria página usa. O Python é lido pelo `calcular.py` das funções que
  fizeram a conta, **sem comentários nem docstrings**. Mudou o cálculo no app,
  rode o `calcular.py` e o `montar_html.py`.
- Um `dados.json` antigo, sem o código, faz o `montar_html.py` parar com aviso.
- **A página é pública:** o código e o método ficam visíveis pra quem tiver o
  link.

## Filtro da P2.1 (opcional)

Botões **Todos / Sim / Não** no alto da página, acima das abas, pra a pergunta
"Utiliza água encanada do sistema de abastecimento de água da cidade (P2.1)"
(coluna `UTILIZA_AGUA_ENCANADA`). Valem pras três abas.

- **Como funciona:** a página não guarda resposta por resposta, só somas. Por
  isso o `calcular.py` roda a mesma conta três vezes (todos, só SIM, só NÃO) e
  cada linha do `dados.json` tem o campo `filtro`. A página só troca qual das
  três está lendo. O `dados.json` e o HTML ficam maiores (cerca de 1,3 MB e
  6,2 MB).
- **"Todos" é igual ao que já estava publicado** (conferido linha a linha).
- **Peso:** continua o da amostra inteira, sem recalibrar pro subgrupo.
- **O grupo NÃO é pequeno:** de 558 a 1.378 entrevistas por ano nas 34 cidades,
  e a maioria das combinações cidade x ano tem menos de 30 (base pequena,
  com *). **IAG, IAC, IFA e IQPA não têm nenhuma resposta nesse grupo**: ficam
  desligados na lista de índices, e o painel avisa.
- **Conferência no script:** o Total tem que ser a soma das cidades em cada
  filtro, e SIM + NÃO não pode passar de "todos" (hoje dá exatamente "todos").
- **CSV:** baixa o filtro ligado, com a coluna `filtro_p2_1`.
- Um `dados.json` antigo, sem o campo `filtro`, faz o `montar_html.py` parar
  com aviso.

## O que entra

- **Os 11 índices do app** (IAG, IQPA, ICA, IFA, IAC, IACOM, IAA, IMC, IMRU,
  IMRS, IM), com a conta da aba Índices.
- **ISDE:** P23, satisfação com o destino do esgoto, de 2022 a 2026. Em 2026 a
  coluna de média veio vazia, então a média é montada a partir da resposta.
- **ICCE e ICTE**, confiança na coleta e no tratamento de esgoto, **só em
  2026**. São o IMCE e o IMCT do banco: cada um é a média de 3 frases de
  concordância. A P26/P26.1 de 2022–2025 nunca foi feita na PLENA.
- **Diferença** entre os anos no método escolhido: uma coluna por par de anos
  seguidos e uma pro período todo. Verde quando subiu, laranja quando caiu.

Os detalhes e o porquê de cada escolha estão no começo de `calcular.py` e
nas notas do próprio painel.
