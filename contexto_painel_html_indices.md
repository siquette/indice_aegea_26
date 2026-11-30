# Painel HTML "Índices PLENA, 34 cidades" — contexto pra continuar

> Escrito em 26/11/2026, **atualizado em 30/11/2026** (ler a seção 0 primeiro).
> Painel separado do app Streamlit e do ETL. Quem lê (humano ou Claude): isto é
> o estado atual, as decisões e o que ficou aberto.

## 0. Atualização 27 e 30/11 (vale sobre o resto do doc onde houver diferença)

**Publicação:** GitHub Pages, https://siquette.github.io/indice_aegea_26/
(repo `siquette/indice_aegea_26`, arquivos na raiz; a página é o `index.html`).
Página e repo do painel são públicos; o Ro foi avisado e disse em 30/11 que não
tem problema.

**27/11:** coluna ao lado da cidade troca entre UF, Unidade de negócio e
Regional (`cidades_unidades.csv`, divisão da empresa, não IBGE).

**30/11, aba "Entenda a variação"** (publicada em 30/11):
- abas "Painel" e "Entenda a variação"; `#variacao` no fim do endereço abre
  direto na explicação. O mecanismo de abas serve pra próximas seções.
- conteúdo em `aba_variacao.html` (CSS, texto e JS), colado pelo
  `montar_html.py`. Usa só os dados já embutidos na página.
- público: cliente e analista, texto simples; bloco fechado "Para quem é
  técnico".
- três jeitos: pontos, p.p. da escala, variação relativa (esta **com aviso**,
  contando do 0 e do 1; recomendação "evite"). Exemplo inventado de 2 grupos de
  10 pessoas pra mostrar que % da escala não é % de pessoas.
- abre em IMC, Total, 2022→2026. Resultados batem com a tabela do painel (conta
  com 4 casas); `≈` com explicação quando a conta à mão difere.
- o Ro tinha apagado à mão do `index.html` as notas "Unidade de negócio e
  Regional" e "UF de Novo Progresso": saíram também do gerador.
- a confirmar: frase "quanto maior, melhor a avaliação" e a coluna
  "Recomendação" (redigidas pelo Claude).

**30/11, subtotais por Unidade de negócio e Regional** (publicados em 30/11,
commit `fecd9f3`). Substitui a pergunta sobre "diretoria e superintendência":
o Ro mandou a lista em PDF (a mesma do `cidades_unidades.csv`) e confirmou a
regra das 34 cidades.
- "Ver por: Cidade / Unidade / Regional". Em grupo, o analista marca uma ou
  várias; vê cada uma, o Total e a linha "Marcadas juntas" (união, sem contar
  cidade 2 vezes; não aparece quando seria o próprio Total ou quando uma opção
  já contém as outras). Até 3 com cor no gráfico. 3º quadro e CSV também por
  grupo.
- Opções: R1 (MT1, MT2, Mato Grosso do Sul), R3 (Manaus/Barcarena,
  Teresina/Timon, Rondônia 2 de 3), R4 (4 ADRs, ADR - TOTAL, Prolagos);
  regionais R1 13, R3 5 de 22, R4 16. Fora por não ter cidade entre as 34:
  R5 Sul, Crato, Ceará, Pará, Piauí.
- Conta: `calcular.py` grava `soma_nota`, `soma_peso`, `soma_nota_peso` por
  linha; a página soma (com peso Σnota×peso ÷ Σpeso; sem peso Σnota ÷ n). Não é
  média das cidades. O script para sem gravar se as somas não baterem com o app
  ou se as cidades somadas não derem o Total.
- Testado com o banco real (lido do repo `siquette/banner`; 27/11, md5
  `d1c10ebc1f9b860c9fad4b7fe6e3775d`; números idênticos aos do banco de 25/11 e
  à página publicada em 27/11 nas 2.168 linhas), pandas 2.3.3 e 3.0.5: 15 grupos
  e 63 combinações contra `compute_index_trend` rodado no banco filtrado, sem
  diferença na 2ª casa.

**30/11 à tarde, seletor "Diferença em" nas tabelas** (entregue; falta o Ro
subir os 4 arquivos: `index.html`, `montar_html.py`, `aba_variacao.html`,
`README.md`).
- Pedido: analista e cliente estão acostumados cada um com um método; quem usa a
  página escolhe como ver a **diferença entre os anos e no período**. Os índices
  (notas por ano) **não mudam**.
- Três opções: **Ponto da escala** (abre assim, como antes), **Pontos
  percentuais** (pontos × 25) e **Variação relativa** ((final − inicial) ÷
  inicial, contando do zero). IMC Total com peso 25→26: −0,40 / −10,0 p.p. /
  −11,7%.
- Vale nas duas tabelas (os dois seletores andam juntos). Cor e ordenação seguem
  o método escolhido. Passar o mouse mostra os três. Uma linha ao lado explica o
  método; na relativa, avisa que o ranking pode mudar.
- Não muda: gráfico, notas, CSV, `calcular.py`, `dados.json`.
- Testado (Chrome/Linux, banco real): 196 estados em ponto da escala iguais à
  publicada; 27.090 diferenças em cada método contra conta em Python; notas
  iguais nos três; CSV idêntico; subtotais e aba de variação repetidos sem falha.
  Sem rolagem lateral na tabela principal em 1140–1366. **Não testado:** Windows,
  Edge/Firefox/Safari.

**Versão rejeitada (não subir):** mais cedo em 30/11 o Claude entregou um botão
"Mostrar em: Nota 1–5 | % da escala" que mudava os valores dos índices. Não era o
pedido (o Ro respondeu "pode" sem responder às perguntas e o Claude seguiu o
padrão dele). O repo não recebeu essa versão. Lição: mostrar o desenho e
confirmar antes de construir.

**Aberto:**
- **Erro que está no ar** (entrou com a coluna UF; não corrigido, aguarda
  "pode"): ordenar pela coluna UF separa o bloco de Mato Grosso e põe Campo
  Grande (MS) no meio, porque a chave é o texto "UF + cidade". Unidade e
  Regional ordenam certo. Correção pequena no `montar_html.py`.
- Já existia (modo ponto da escala, não alterado): em 8 de 2.097 variações
  (cidades + Total, com peso) a tela mostra 0,01 a menos que o arredondamento
  exato (ponto flutuante; ex.: Ariquemes IAG 22→23, 0,195 aparece +0,19).
- Já existia: o 3º quadro, em algumas cidades no modo ponto da escala, tem
  rolagem lateral de até 32 px em 1366 e 1140. Em p.p. e relativa não tem.
- No celular as tabelas continuam com rolagem lateral (como antes).
- Qual peso é o oficial nos subtotais? Faz diferença grande (R1, ICA 2025:
  4,02 com peso, 3,68 sem). A página abre em "Com peso"; o docstring do
  `get_weights` do app registra (15/09) que "no geral costuma usar os dados não
  ponderado".
- O repo `siquette/banner` estava público em 30/11 com o banco entrevista por
  entrevista; recomendado ao Ro deixar privado. Conferir.
- O repo do painel recebeu em 30/11 arquivos extras (`dados.json` antigo, sem as
  somas; `painel.qmd`, `painel.html`, `indices_plena_34_cidades.html`). Não
  afetam a página; o `montar_html.py` atual para se usar esse `dados.json`.

## 1. O que é

Um arquivo HTML (~5,4 MB, um arquivo só, com o Plotly dentro). Abre em
qualquer navegador, sem internet e sem Python. É pra analista ou cliente; não é
o app.

Mostra a média de cada índice (escala de 1 a 5) por cidade e ano nas
**34 cidades da operação PLENA que têm entrevista nos 5 anos (2022–2026)**, e
os subtotais por unidade de negócio e regional dessas cidades.

## 2. Código e como gerar

- `calcular.py`: lê o banco do app e grava `dados.json`. Usa as funções do
  app (`metadata`, `crosstab_engine.get_weights`,
  `indices.compute_index_trend` e `indices.media_values`), pra o número ser o
  mesmo do app.
- `montar_html.py`: lê `dados.json`, `cidades_unidades.csv` e
  `aba_variacao.html` e grava `indices_plena_34_cidades.html` (no Pages,
  renomear pra `index.html`). A interação toda é JavaScript na página. Um
  `dados.json` antigo (sem as somas) faz ele parar com aviso.
- `README.md`: como rodar.

Os scripts foram pensados pra ficar em `tools/painel_indices/` no repositório
do app (`siquette/banner`). Rodar no Anaconda Prompt (Windows, conda), com o
ambiente do app ativado, na pasta do repositório:

```
python tools/painel_indices/calcular.py      # opcional: --banco CAMINHO.parquet
python tools/painel_indices/montar_html.py
```

Banco das páginas de 30/11: `data/processed/df_completo_2026.parquet` de
27/11 (md5 `d1c10ebc1f9b860c9fad4b7fe6e3775d`). A publicada em 27/11 usava o de
25/11 (md5 `87eea9662286b9f115efc0ac574becd9`: grafias unificadas, UF de Novo
Progresso corrigida pra PARÁ). Os dois dão os mesmos números no painel.

## 3. O que o painel tem

**Parte 1, um índice, todas as cidades (ou os grupos marcados):**
- seletor de índice, agrupado em "Série 2022 a 2026" e "Só 2026 (medida
  nova, sem série)";
- botão com peso / sem peso;
- "Ver por": Cidade, Unidade ou Regional;
- gráfico de linha: Total das 34 cidades (preto no tema claro, branco no
  escuro), as cidades em cinza, e você destaca cidades clicando ou
  escolhendo;
- tabela cidade × ano, ordenável, mais as colunas de diferença, o seletor
  "Diferença em" e um botão de CSV.

**Parte 2, uma cidade ou grupo, todos os índices:** tabela índice × ano, mais
as colunas de diferença (mesmo seletor), com o grupo "Só 2026" separado no fim.

**Cores:**
- nível do índice em cada ano: rampa azul (claro = baixo, escuro = alto);
- diferença: **verde = subiu, laranja = caiu**, mais forte quanto maior a
  mudança;
- diferença com base pequena (menos de 30 entrevistas em um dos dois anos):
  aparece com * e **sem cor**.

**Colunas de diferença:** 22→23, 23→24, 24→25, 25→26 e "Período" (do primeiro
ao último ano do índice).

## 4. Índices e de onde vêm

| Índice | Fonte | Anos |
|---|---|---|
| IAG, IQPA, ICA, IFA, IAC, IACOM, IAA, IMC, IMRU, IMRS, IM | `compute_index_trend` do app (IAG = P46; IACOM com a regra de quem não teve contato = 3) | 2022–2026 |
| **ISDE**, satisfação com o destino do esgoto | **P23** do banco (no questionário do Ro é a P22). 2022–2025: `P23_media`. 2026: a `P23_media` veio vazia, então a média é montada da resposta (Totalmente insatisfeito = 1 … Totalmente satisfeito = 5) | 2022–2026 |
| **ICCE**, confiança na coleta de esgoto | IMCE do banco (N26_032/N26_033) = média de 3 frases de concordância: N26_085, N26_176, N26_177 | só 2026 |
| **ICTE**, confiança no tratamento de esgoto | IMCT do banco (N26_034/N26_035) = média de N26_178, N26_179, N26_180 | só 2026 |

Fatos conferidos no banco:
- **ICCE/ICTE recalculados** (média das 3 frases por pessoa, colocada na
  faixa) batem com a faixa do indicador do banco em **100%** das 13.149
  entrevistas de 2026.
- **A P26/P26.1** (confiança na coleta e no tratamento, escala de confiança)
  **nunca foi feita na PLENA**: só em PPPs e no CRATO, de 2022 a 2025. Em
  2026 não tem resposta nem no arquivo original (conferido no bruto). Por
  isso, nas 34 cidades, ICCE/ICTE só existem em 2026.
- **P23 em 2022 e 2023:** ~1.700 entrevistas (de 93 mil, todas as operações)
  em que a resposta e a `P23_media` não batem. O painel usa a média do
  banco, como o app. Fica anotado como problema do arquivo de origem.

Totais das 34 cidades, com peso (2022 → 2026): IAG 3,77 → 3,45; IMC 3,73 →
3,00; ISDE 3,51 → 3,30; ICCE (2026) 3,23; ICTE (2026) 3,19.

## 5. Decisões de método

- **Cidades:** PLENA com entrevista nos 5 anos, comparando o nome sem
  acento e sem maiúscula. São 34. O nome exibido sai com preposição
  minúscula ("Duque de Caxias").
- **Peso:** dentro de uma mesma cidade e ano da PLENA o PESO é igual pra
  todo mundo, então as células cidade × ano dão o mesmo com e sem peso; só
  os Totais e os subtotais mudam.
- **Efeito de composição:** o Total das 34 é sempre o mesmo conjunto de
  cidades. Por isso ele não bate com o Total da PLENA inteira, que muda de
  composição ano a ano (68/72/93/90/66 cidades). Sem peso, um subtotal também
  muda quando muda a quantidade de entrevistas em cada cidade.
- **Base pequena:** menos de 30 entrevistas.
- **ICCE/ICTE** ficam num bloco separado, sem variação, e não se ligam a
  nenhuma série antiga.

## 6. Unidades (conversa de 26/11 e 30/11)

- **Pontos da escala:** diferença absoluta (final − inicial), na escala
  de 1 a 5.
- **% da escala:** (nota − 1) × 25. Não é nota ÷ 5 (a pior nota daria 20%).
  Conversão conhecida como POMP (Cohen, Cohen, Aiken & West, 1999).
- **p.p. da escala:** a mesma diferença em pontos, × 25.
- **Variação relativa (%):** (final − inicial) ÷ inicial. Em índice de escala
  **não é recomendada**: o mesmo passo de 1 ponto dá −20% (de 5 pra 4) ou −50%
  (de 2 pra 1), e o resultado muda conforme o ponto de partida da contagem
  (IMC 2022→2026: −19,6% contando do 0, −26,8% contando do 1). Também inverte a
  comparação entre cidades (Confresa −1,36 ponto/−32,2%; Búzios −1,29/−33,6%).
  Mesmo assim é uma **opção da tabela a pedido do Ro (30/11)**, contando do zero,
  com aviso ao lado.
- **Cuidado ao apresentar:** "% da escala" não é "% de pessoas" (não é
  top-2 box).

## 7. Possíveis próximos passos (nada pedido ainda)

- Top-2 box (% que deu nota 4 ou 5) por cidade e ano, se o cliente quiser
  "% satisfeitos" (precisa mudar o `calcular.py`).
- Mapa das 34 cidades com a variação do período.
- Perguntar a quem gerou o arquivo: a P23_media vazia em 2026; as ~1.700
  divergências da P23 em 2022–2023; a ausência da P26/P26.1 em 2026.

## 8. Como trabalhar comigo (Claude)

- PT-BR informal; explicar o porquê antes do como; me corrigir direto.
- Discutir antes; só criar ou alterar código depois do **"pode"** (vale
  inclusive pra "é só pergunta, não cria code").
- Confirmar que entendeu antes de construir (o Ro tem dislexia e pode
  explicar de um jeito que dá margem a outra leitura).
- Testar com o banco real e dizer o que não foi testado.
- Ambiente do Ro: Windows + conda (Python 3.13, pandas 2.3.3).
