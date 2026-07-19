# 🏆 FIFA World Cup Analytics

Aplicação completa de **Analytics Engineering** sobre o histórico da Copa do Mundo da FIFA (1930–2014): pipeline de ETL, engenharia de features, análise exploratória automatizada, um dashboard interativo em Dash e um módulo de Machine Learning para prever probabilisticamente o campeão da próxima Copa.

Projeto construído como *case* de portfólio para as áreas de Data Engineering / Data Science / Analytics Engineering, com foco em código limpo, modular, tipado e testável.

> ⚠️ **Sobre o dataset**: os arquivos de origem (`WorldCups.csv`, `WorldCupMatches.csv`) cobrem as edições de **1930 a 2014** (20 Copas). As edições de 2018 e 2022 não estão incluídas — isso é tratado como uma limitação explícita do projeto, discutida na seção [Melhorias Futuras](#-melhorias-futuras).

---

## 📸 Screenshots

| Início                                  | História                                      |
| --------------------------------------- | --------------------------------------------- |
| ![Início](reports/screenshots/home.jpg) | ![História](reports/screenshots/historia.jpg) |

| Comparação                                        | Insights                                      |
| ------------------------------------------------- | --------------------------------------------- |
| ![Comparação](reports/screenshots/comparacao.jpg) | ![Insights](reports/screenshots/insights.jpg) |

| Previsão                                      |
| --------------------------------------------- |
| ![Previsão](reports/screenshots/previsao.jpg) |

---

## 📐 Arquitetura

O projeto segue uma arquitetura em camadas, onde cada estágio do pipeline consome a saída do anterior e persiste seu próprio resultado em `data/processed/` ou `models/`:

```text
data/raw (CSV brutos)
     │
     ▼
src/ingestion      → leitura + validação estrutural dos CSVs brutos
     │
     ▼
src/processing      → limpeza (ETL): dedupe, parsing, padronização de nomes/tipos
     │
     ▼
src/features         → engenharia de features (por seleção, por Copa, tendências, dataset de ML)
     │
     ├──▶ src/models  → treino comparativo, seleção do melhor modelo, SHAP, previsão
     │
     └──▶ src/visualization + src/dashboard → app.py (Dash multi-página)
```

Nenhuma camada faz o trabalho da anterior: `processing` nunca lê CSVs brutos diretamente, `features` nunca faz parsing de texto, e o dashboard nunca recalcula estatísticas de negócio — ele só lê os artefatos já processados (com cache via `functools.lru_cache`).

---

## 🛠️ Tecnologias

| Categoria        | Stack                                                   |
| ---------------- | ------------------------------------------------------- |
| Linguagem        | Python 3.14                                             |
| Dados            | pandas, numpy, scipy                                    |
| Machine Learning | scikit-learn, XGBoost, LightGBM, CatBoost, Optuna, SHAP |
| Visualização     | Plotly, Kaleido                                         |
| Dashboard        | Dash, Dash Bootstrap Components (tema `CYBORG`)         |
| Utilitários      | pycountry (mapeamento ISO3 para o mapa coroplético)     |

---

## 📁 Estrutura do Projeto

```text
worldcup/
│
├── data/
│   ├── raw/                 # CSVs originais do dataset FIFA World Cup
│   ├── processed/           # Saídas limpas do ETL e das features (CSV)
│   └── external/            # Reservado para dados externos futuros (Elo, FIFA ranking, ...)
│
├── notebooks/
│   └── 01_eda.ipynb         # ETL + EDA executável, ponta a ponta
│
├── src/
│   ├── ingestion/           # Leitura e validação estrutural dos CSVs brutos
│   ├── processing/          # Limpeza (ETL): clean_cups.py, clean_matches.py, run_etl.py
│   ├── features/            # team_stats, team_cup_history, cup_stats, trends, insights, ml_features
│   ├── models/               # model_configs, train, evaluate, explain (SHAP), predict
│   ├── visualization/       # theme.py (paleta/tema dark) + charts.py + specialty.py (builders Plotly)
│   ├── dashboard/           # data_loader (cache), data_transforms, components/, pages/ (7 páginas)
│   └── utils/                # config (paths), logging_config, i18n (PT-BR), country_utils
│
├── reports/
│   └── screenshots/          # Capturas de tela do dashboard (usadas neste README)
│
├── models/                    # Artefatos treinados (best_model.joblib, SHAP, metadados, comparação)
│
├── app.py                     # Entry point do dashboard Dash
├── requirements.txt
├── README.md
└── .gitignore
```

Todo código em `src/` segue: **type hints**, **docstrings** (Google style), **logging** estruturado, **tratamento de erros** explícito e **funções pequenas e modulares** — sem comentários redundantes que apenas repetem o que o código já diz.

---

## 🚀 Como Executar

### 1. Ambiente

```bash
python -m venv .venv
source .venv/Scripts/activate    # Windows (Git Bash) — use .venv\Scripts\activate no cmd/PowerShell
pip install -r requirements.txt
```

### 2. Pipeline de dados (ETL → Features → ML)

Execute em sequência (cada etapa persiste seus artefatos em `data/processed/` ou `models/`):

```bash
python -m src.processing.run_etl          # limpeza dos CSVs brutos
python -m src.features.build_features      # estatísticas por seleção / por Copa
python -m src.features.build_ml_dataset    # dataset de treino + candidatos à próxima Copa
python -m src.models.train                 # treina, compara e seleciona o melhor modelo (SHAP incluído)
python -m src.models.predict               # gera o ranking probabilístico da próxima Copa
```

### 3. Dashboard

```bash
python app.py
```

Acesse **[http://127.0.0.1:8050](http://127.0.0.1:8050)**.

### 4. Notebook de EDA

```bash
jupyter notebook notebooks/01_eda.ipynb
```

---

## 🖥️ Páginas do Dashboard

| Página         | Conteúdo                                                                                                                                                   |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Início**     | KPIs gerais (Copas, países campeões, partidas, gols, público) + mapa coroplético de títulos por país                                                       |
| **História**   | Linha do tempo dos campeões, títulos e participações por seleção, evolução de gols, distribuição por continente (sunburst) — com filtro de período         |
| **Seleções**   | Perfil detalhado de uma seleção: radar chart, série histórica de desempenho, estatísticas, tabela por edição (com exportação CSV)                          |
| **Jogos**      | Filtros por ano/fase/seleção; distribuição de gols, heatmap fase×década, placares mais comuns, distribuição de resultados                                  |
| **Comparação** | Compara duas seleções lado a lado: radar sobreposto, barras, tabela comparativa, evolução histórica                                                        |
| **Insights**   | Descobertas automáticas: Top 10 (campeões, ataques, defesas, públicos, goleadas), vantagem de jogar em casa, tendência de gols, seleções em ascensão/queda |
| **Previsão**   | Ranking probabilístico do campeão da Copa de 2026, gauge do favorito, importância de features, SHAP summary plot, comparação entre os 5 modelos treinados  |

Todas as páginas são responsivas (sidebar colapsa em *offcanvas* no mobile) e todo gráfico permite exportação em PNG (ícone da câmera na barra do Plotly) além de exportação de tabelas em CSV.

---

## 🤖 Modelo Preditivo

### Objetivo

Estimar, para cada seleção candidata, a probabilidade de ser campeã da próxima Copa do Mundo (2026), com base **exclusivamente** no histórico contido neste dataset.

### Engenharia de features (sem vazamento de dados)

Para cada aparição `(Ano, Seleção)`, as features usam **apenas informação anterior àquela edição** — títulos, vices, semifinais, quartas de final, vitórias/empates/derrotas, saldo de gols, médias de gols, aproveitamento, desempenho nas últimas 3 e 5 Copas (*rolling features*), tendência de evolução (regressão linear sobre o histórico), tempo desde o último título, fator de mando (sede) e continente/confederação. O alvo é binário: a seleção foi campeã daquela edição?

### Modelos treinados e comparados

`LogisticRegression`, `RandomForestClassifier`, `XGBoost`, `LightGBM`, `CatBoost` — cada um com:

- **Validação cruzada** `StratifiedGroupKFold` (agrupada por ano, para nunca vazar dados da mesma Copa entre treino/teste)
- **Otimização de hiperparâmetros** via **Optuna** (25 trials por modelo, maximizando ROC AUC out-of-fold)
- **Threshold de decisão** adjusted para maximizar F1 (o corte padrão de 0.5 não faz sentido com ~4,7% de positivos)

### Resultado da comparação (validação cruzada out-of-fold)

| Modelo                             | Acurácia | Precisão | Recall | F1    | ROC AUC   | Acerto Top-1 | Acerto Top-3 |
| ---------------------------------- | -------- | -------- | ------ | ----- | --------- | ------------ | ------------ |
| **Regressão Logística (vencedor)** | 0.887    | 0.241    | 0.650  | 0.351 | **0.870** | 35%          | **70%**      |
| Random Forest                      | 0.734    | 0.140    | 0.900  | 0.242 | 0.829     | 10%          | 45%          |
| XGBoost                            | 0.960    | 1.000    | 0.150  | 0.261 | 0.831     | 20%          | 55%          |
| LightGBM                           | 0.824    | 0.176    | 0.750  | 0.286 | 0.827     | 10%          | 55%          |
| CatBoost                           | 0.809    | 0.165    | 0.750  | 0.270 | 0.835     | 20%          | 45%          |

O modelo vencedor é escolhido automaticamente por ROC AUC (com desempate por Acerto Top-1). Métricas de "Acerto Top-1/Top-3" são uma métrica de negócio criada especificamente para este problema: **em quantas Copas históricas o modelo teria ranqueado o campeão real em 1º (ou entre os 3 primeiros) lugares**, entre todos os participantes daquela edição — muito mais informativo que acurácia bruta num problema com ~95% de classe negativa por construção (só existe 1 campeão por Copa).

### Explicabilidade (XAI)

- **Feature importance** global do modelo vencedor
- **SHAP summary plot** (beeswarm) mostrando o impacto de cada feature nas previsões
- Para cada seleção no ranking final, uma **justificativa em linguagem natural** é gerada a partir das features com maior contribuição SHAP positiva para aquela seleção específica

### Previsão final

O ranking é normalizado para somar 100% entre as seleções candidatas (times que apareceram em pelo menos uma das últimas 3 Copas registradas). Um **intervalo de confiança** (percentis 5%–95%) é estimado via **bootstrap**: o modelo vencedor é re-treinado 150 vezes sobre reamostragens do conjunto de treino, gerando uma distribuição de probabilidades por seleção.

**Top 5 (execução de referência):** Alemanha (7.3%) · Brasil (6.8%) · Argentina (6.7%) · México (6.6%) · Estados Unidos (6.0%)

> ⚠️ **Aviso**: esta é uma **estimativa estatística baseada apenas no histórico disponível**, não uma garantia do resultado real. O dataset não inclui as Copas de 2018 e 2022, e o modelo não incorpora elenco atual, lesões, forma recente ou rankings FIFA/Elo — fatores que modelos esportivos de ponta tipicamente usam para melhorar a capacidade preditiva.

---

## 📊 Resultados Obtidos (Análise Exploratória)

Alguns dos principais insights gerados automaticamente pelo módulo `src/features/insights.py`:

- 🏆 **Brasil** é o maior campeão (5 títulos) e a seleção com mais participações (20/20 edições)
- 🏠 **Vantagem de jogar em casa é real**: países-sede venceram o título em **30%** das edições que sediaram, com aproveitamento médio de **68%** (sede) contra **38%** (visitante)
- ⚽ A **média de gols por partida vem caindo** historicamente: de 3.89 (1930) para 2.67 (2014)
- 📉 Correlação **forte negativa** (r=-0.61) entre número de seleções classificadas e média de gols por partida — mais times no torneio, futebol mais defensivo/equilibrado
- 📈 Seleções com maior tendência de evolução ao longo da história incluem casos como Grécia (campeã inesperada da Euro, consistência crescente na Copa) e Coreia do Sul

---

## 🔮 Melhorias Futuras

Este projeto usa **apenas** os dados presentes no dataset original para a previsão principal, por design — mas a arquitetura já isola claramente onde novas fontes se encaixariam (`data/external/`, novas colunas em `src/features/ml_features.py`):

- **Rankings Elo e FIFA** históricos, como feature contínua de força relativa entre seleções (hoje aproximada indiretamente via títulos/aproveitamento)
- **Dados de elenco atual** (valor de mercado agregado, idade média, jogadores em ligas top-5) para capturar qualidade do time *atual*, não apenas o histórico em Copas
- **Forma recente fora da Copa** (eliminatórias, amistosos, torneios continentals) — o modelo hoje só enxerga desempenho *dentro* de Copas do Mundo
- **Edições de 2018 e 2022** incorporadas ao dataset histórico, ampliando a base de treino de 20 para 22 Copas
- Modelos **multiclasse/ranking** (ex: `LambdaMART`) que otimizam diretamente a ordenação do ranking, em vez de um classificador binário por seleção
- Deploy do dashboard (Docker + servidor WSGI) e testes automatizados (`pytest`) para os módulos de `src/`
