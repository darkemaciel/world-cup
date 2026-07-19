# PRD — FIFA World Cup Analytics

**Documento**: Product Requirements Document
**Produto**: FIFA World Cup Analytics — plataforma de analytics e previsão sobre o histórico da Copa do Mundo da FIFA
**Status**: Implementado (v1.0)
**Dataset base**: `WorldCups.csv`, `WorldCupMatches.csv` — edições de 1930 a 2014 (20 Copas)

---

## 1. Visão Geral

O FIFA World Cup Analytics é uma aplicação de dados ponta a ponta que transforma o histórico bruto da Copa do Mundo da FIFA em um produto analítico interativo: um pipeline de ETL e engenharia de features, uma camada de análise exploratória automatizada, um dashboard web interativo (Dash, tema escuro, em português) e um módulo de Machine Learning que estima probabilisticamente o campeão da próxima edição.

O produto foi concebido como um *case* de portfólio de nível sênior para as áreas de Data Engineering, Data Science e Analytics Engineering, priorizando arquitetura em camadas bem definida, código tipado e testável, e uma experiência de usuário final coerente e profissional.

## 2. Problema / Motivação

Dados históricos de futebol costumam existir apenas como planilhas brutas, difíceis de explorar e sem nenhuma camada de inteligência sobre eles. Não existe, a partir dos CSVs originais, uma forma direta de responder perguntas como "qual seleção tem o melhor aproveitamento histórico?", "existe vantagem real de jogar em casa?" ou "quem tem a maior chance de ser campeão da próxima Copa?" — cada pergunta exigiria escrever análises ad hoc repetidamente.

O produto resolve isso entregando:
- Dados limpos e confiáveis, com toda a qualidade de dados do dataset original (linhas vazias, duplicados, nomes inconsistentes) tratada uma única vez, na origem.
- Um conjunto de features de negócio reutilizáveis (por seleção e por edição) que qualquer análise futura pode consumir sem reprocessar os brutos.
- Uma interface visual que responde às principais perguntas analíticas sem exigir conhecimento de código.
- Uma estimativa quantitativa e explicável de quem tem maior chance de vencer a próxima Copa, com transparência total sobre suas limitações.

## 3. Objetivos do Produto

### Objetivos primários
1. Disponibilizar um pipeline de ETL robusto que produza datasets limpos e versionáveis a partir dos CSVs brutos da FIFA.
2. Gerar automaticamente estatísticas de negócio por seleção e por edição da Copa, reutilizáveis por qualquer camada consumidora (dashboard, notebook, futuras integrações).
3. Responder, de forma automatizada e reprodutível, a um conjunto fixo de perguntas analíticas de negócio (ver seção 6.3).
4. Entregar um dashboard web interativo, em português, com tema escuro, responsivo, cobrindo história, times, jogos, comparações e insights.
5. Produzir um ranking probabilístico do campeão da próxima Copa do Mundo (2026), com intervalo de confiança e justificativa explicável (XAI) por seleção.

### Objetivos secundários
- Servir como referência de arquitetura (camadas isoladas, sem duplicação de lógica de negócio) para projetos futuros de analytics engineering.
- Deixar explicitamente documentado o caminho de evolução do modelo preditivo (novas fontes de dados) sem exigir refatoração da arquitetura existente.

## 4. Público-Alvo

| Persona | Necessidade |
|---|---|
| Recrutador / avaliador técnico | Avaliar rapidamente a qualidade de engenharia, arquitetura e boas práticas do candidato |
| Torcedor / entusiasta de futebol | Explorar de forma visual e interativa a história da Copa do Mundo |
| Analista de dados / cientista de dados | Reutilizar os datasets processados (`data/processed/`) e os módulos de `src/features` para análises próprias |
| O próprio autor do projeto | Portfólio demonstrável em entrevistas e redes profissionais |

## 5. Escopo do Produto

### 5.1 Dentro do escopo
- ETL completo dos dois arquivos brutos do dataset FIFA World Cup (1930–2014).
- Engenharia de features por seleção, por edição e de tendência temporal.
- Módulo de insights automatizados (Top 10s, vantagem de mandante, tendência de gols, evolução por seleção).
- Dashboard Dash com 7 páginas (ver seção 6.2), em português, tema escuro, responsivo.
- Exportação de dados (CSV) e gráficos (PNG) diretamente do dashboard.
- Módulo de Machine Learning para previsão do campeão da próxima Copa, com comparação entre 5 modelos, seleção automática do melhor, explicabilidade via SHAP e feature importance, e intervalo de confiança via bootstrap.
- Notebook de EDA executável ponta a ponta, replicando a lógica de negócio a partir dos módulos de `src/`.
- Documentação (`README.md`) com arquitetura, instruções de execução, resultados e limitações.

### 5.2 Fora do escopo (nesta versão)
- Incorporação de dados externos (rankings Elo/FIFA, elenco atual, forma recente fora da Copa) — ver Roadmap (seção 11).
- Edições de 2018 e 2022 (não presentes no dataset de origem).
- Autenticação, multiusuário, persistência de preferências ou qualquer camada de backend além do processo Dash local.
- Deploy em produção (Docker, servidor WSGI, CI/CD) — mencionado apenas como melhoria futura.
- Suíte de testes automatizados (`pytest`) — estrutura (`tests/`) reservada, porém não implementada nesta versão.
- Internacionalização para outros idiomas além do português (código e dados internos permanecem em inglês por design, mas a UI não oferece troca de idioma).

## 6. Requisitos Funcionais

### 6.1 Pipeline de Dados

| ID | Requisito |
|---|---|
| RF-01 | O sistema deve ingerir `WorldCups.csv` e `WorldCupMatches.csv`, validando a presença das colunas esperadas antes de prosseguir. |
| RF-02 | O sistema deve remover linhas de preenchimento vazias e partidas duplicadas do dataset de partidas. |
| RF-03 | O sistema deve padronizar nomes de seleções/países inconsistentes (variações históricas, artefatos de scraping, encoding corrompido) para um nome canônico único por entidade. |
| RF-04 | O sistema deve normalizar datas, tipos numéricos e categóricos (fase da partida, resultado, etc.). |
| RF-05 | O sistema deve persistir os datasets limpos em `data/processed/` para consumo por qualquer camada posterior, sem necessidade de reprocessar os brutos. |
| RF-06 | O sistema deve calcular, por seleção, ao menos: participações, jogos disputados, vitórias/empates/derrotas, gols marcados/sofridos, saldo de gols, aproveitamento, títulos, vice-campeonatos, médias de gols. |
| RF-07 | O sistema deve calcular, por edição da Copa, ao menos: número de jogos, número de seleções, país e continente-sede, público total e médio, média de gols. |
| RF-08 | O sistema deve calcular tendência de evolução de desempenho por seleção ao longo do tempo. |

### 6.2 Dashboard

| ID | Página | Requisito |
|---|---|---|
| RF-09 | Início | Exibir KPIs gerais (Copas realizadas, países campeões, total de partidas, total de gols, média de gols/jogo, público total) e um mapa coroplético de títulos por país. |
| RF-10 | História | Exibir linha do tempo dos campeões, títulos e participações por seleção, evolução da média de gols e distribuição de títulos por continente, com filtro de período. |
| RF-11 | Seleções | Permitir selecionar uma seleção e exibir seu perfil (radar chart), série histórica de desempenho, estatísticas-resumo e tabela detalhada por edição, com exportação em CSV. |
| RF-12 | Jogos | Permitir filtrar partidas por ano, fase e seleção, exibindo distribuição de gols, heatmap fase×década, placares mais comuns e distribuição de resultados. |
| RF-13 | Comparação | Permitir selecionar duas seleções e compará-las via radar sobreposto, gráfico de barras, tabela comparativa e evolução histórica lado a lado. |
| RF-14 | Insights | Exibir automaticamente Top 10 listas (maiores campeões, melhores ataques/defesas, maiores públicos, maiores goleadas) e as respostas às perguntas analíticas centrais do produto (ver 6.3). |
| RF-15 | Previsão | Exibir o ranking probabilístico do campeão da próxima Copa, com gráfico de probabilidades, gauge do favorito, importância de features, SHAP summary plot e comparação entre os modelos treinados. |
| RF-16 | Transversal | Toda página deve ser responsiva (sidebar colapsável em mobile) e todo gráfico deve permitir exportação em PNG; toda tabela relevante deve permitir exportação em CSV. |

### 6.3 Perguntas Analíticas (Insights Automatizados)

O produto deve responder automaticamente, sem intervenção manual, às seguintes perguntas:

1. Quem é o maior campeão da história da Copa do Mundo?
2. Qual seleção mais participou de Copas do Mundo?
3. Qual seleção tem o melhor aproveitamento histórico?
4. Existe vantagem estatística em sediar a Copa do Mundo?
5. A média de gols por partida aumentou ou diminuiu ao longo do tempo?
6. O número de seleções participantes influencia a média de gols por partida?
7. Qual seleção mais evoluiu em desempenho ao longo de sua história?
8. Qual seleção mais caiu de rendimento ao longo de sua história?

### 6.4 Módulo Preditivo

| ID | Requisito |
|---|---|
| RF-17 | O sistema deve construir, para cada aparição histórica `(Ano, Seleção)`, um conjunto de features baseado exclusivamente em informação anterior àquela edição (sem vazamento de dados), incluindo participações, títulos, resultados em fases anteriores, estatísticas de gols, aproveitamento, desempenho nas últimas 3 e 5 Copas, tendência de evolução, tempo desde o último título e fator de mando. |
| RF-18 | O sistema deve treinar e comparar ao menos 5 famílias de modelos de classificação (Regressão Logística, Random Forest, XGBoost, LightGBM, CatBoost). |
| RF-19 | O treinamento deve usar validação cruzada que nunca separe dados de uma mesma edição entre treino e teste, e otimização de hiperparâmetros automatizada. |
| RF-20 | O sistema deve selecionar automaticamente o melhor modelo com base em métricas objetivas (ROC AUC como critério primário). |
| RF-21 | O sistema deve reportar Acurácia, Precisão, Recall, F1 e ROC AUC para todos os modelos comparados, além de uma métrica de negócio específica do domínio (taxa de acerto do campeão real no Top-1/Top-3 do ranking). |
| RF-22 | O sistema deve gerar um ranking probabilístico normalizado (soma 100%) das seleções candidatas à próxima Copa. |
| RF-23 | O sistema deve estimar um intervalo de confiança para cada probabilidade do ranking. |
| RF-24 | O sistema deve gerar, para cada seleção do ranking, uma justificativa em linguagem natural baseada nas features de maior contribuição (SHAP) para aquela previsão específica. |
| RF-25 | O sistema deve exibir de forma clara e visível que a previsão é uma estimativa estatística baseada apenas no histórico disponível, não uma garantia do resultado real, e deve declarar as limitações conhecidas do dataset. |

## 7. Requisitos Não-Funcionais

| ID | Categoria | Requisito |
|---|---|---|
| RNF-01 | Qualidade de código | Todo código em `src/` deve usar type hints, docstrings, logging estruturado e tratamento de erros explícito; funções pequenas e modulares; sem comentários redundantes. |
| RNF-02 | Arquitetura | Camadas do pipeline não podem duplicar responsabilidade: `processing` não lê CSVs brutos, `features` não faz parsing de texto, o dashboard não recalcula estatísticas de negócio (apenas lê artefatos já processados). |
| RNF-03 | Idioma | Toda a interface do dashboard, textos gerados e narrativas de insight devem estar em português. Dados internos e nomes canônicos de seleções/continentes permanecem em inglês, com tradução isolada em uma camada de apresentação dedicada. |
| RNF-04 | Performance | Leituras de artefatos processados pelo dashboard devem ser cacheadas em memória para evitar releitura de disco a cada interação do usuário. |
| RNF-05 | Usabilidade | O dashboard deve seguir um tema visual escuro consistente e responsivo, com paleta de cores validada para acessibilidade (contraste e distinção entre séries). |
| RNF-06 | Reprodutibilidade | O pipeline completo (ETL → features → treino → previsão) deve ser executável do zero via comandos de linha de comando documentados, produzindo resultados consistentes entre execuções (seed fixa). |
| RNF-07 | Transparência do modelo | Toda previsão exibida deve vir acompanhada de explicabilidade (feature importance e/ou SHAP) e de aviso explícito sobre a natureza estatística e as limitações da previsão. |

## 8. Arquitetura (Resumo)

```
data/raw → src/ingestion → src/processing → src/features → src/models (treino/previsão)
                                                    │
                                                    └──▶ src/visualization + src/dashboard → app.py
```

Cada estágio persiste sua saída em disco (`data/processed/` ou `models/`) e o estágio seguinte consome apenas esses artefatos — nunca o estágio anterior é recalculado implicitamente. Detalhes completos de stack, estrutura de diretórios e convenções de código estão em `README.md` e `CLAUDE.md`.

## 9. Métricas de Sucesso

| Métrica | Meta / Resultado |
|---|---|
| Qualidade de dados | 100% das linhas inválidas conhecidas (vazias, duplicadas) removidas do dataset processado |
| Cobertura das perguntas analíticas | 8/8 perguntas da seção 6.3 respondidas automaticamente |
| ROC AUC do modelo vencedor (out-of-fold) | ≥ 0.85 — atingido: **0.870** (Regressão Logística) |
| Acerto do campeão real no Top-3 do ranking (out-of-fold, histórico) | ≥ 60% — atingido: **70%** |
| Cobertura de páginas do dashboard | 7/7 páginas especificadas implementadas e funcionais |
| Exportabilidade | 100% dos gráficos com exportação PNG; tabelas relevantes com exportação CSV |
| Execução ponta a ponta | Pipeline completo (ETL → previsão) executa sem erros a partir de um estado limpo |

## 10. Restrições e Premissas

- O dataset de origem cobre apenas as edições de 1930 a 2014; 2018 e 2022 estão fora do escopo dos dados disponíveis.
- A previsão do campeão de 2026 é feita **exclusivamente** com o histórico disponível — nenhuma fonte de dados externa (rankings, elenco, forma recente) é usada na previsão principal, por decisão de escopo.
- O ambiente de execução é local (não há requisito de deploy em produção nesta versão).
- Times candidatos ao ranking da próxima Copa são aqueles que apareceram em ao menos uma das últimas 3 edições registradas no dataset — uma aproximação razoável de "provável classificado", dada a ausência de dados de eliminatórias em andamento.

## 11. Riscos e Limitações Conhecidas

| Risco | Impacto | Mitigação adotada |
|---|---|---|
| Classe positiva extremamente rara (~4,7% das linhas) distorce métricas tradicionais | Acurácia enganosamente alta em modelos ruins | Métrica de negócio dedicada (acerto Top-1/Top-3) usada como critério de desempate e leitura principal |
| Ausência de 2018/2022 no treino | Modelo desatualizado em relação ao cenário competitivo atual | Aviso explícito na UI e no README; roadmap de incorporação futura |
| Ausência de sinais externos (Elo, FIFA ranking, elenco, forma recente) | Capacidade preditiva limitada frente a modelos esportivos de ponta | Declarado explicitamente como limitação de design; arquitetura já prevê `data/external/` para extensão futura |
| Intervalo de confiança estimado via bootstrap sobre um dataset pequeno (425 linhas de treino) | Intervalos podem ser largos/instáveis | Intervalo exibido de forma transparente junto ao valor pontual, nunca omitido |

## 12. Critérios de Aceite (Definition of Done)

- [x] Pipeline de ETL executa sem erros e produz datasets limpos e validados.
- [x] Todas as estatísticas de negócio (por seleção e por edição) são geradas corretamente e validadas contra fatos históricos conhecidos.
- [x] As 8 perguntas analíticas da seção 6.3 são respondidas automaticamente pelo módulo de insights.
- [x] As 7 páginas do dashboard estão implementadas, funcionais, em português e responsivas.
- [x] Exportação CSV/PNG funcional em todas as páginas aplicáveis.
- [x] 5 modelos treinados, comparados e o melhor selecionado automaticamente, com métricas reportadas.
- [x] Ranking de previsão gerado com intervalo de confiança e justificativa explicável por seleção.
- [x] Aviso de limitação estatística visível na página de Previsão.
- [x] Notebook de EDA executa ponta a ponta sem erros.
- [x] Documentação (`README.md`, `CLAUDE.md`) completa, com arquitetura, instruções de execução e resultados.

## 13. Roadmap (Fora do Escopo desta Versão)

Ver seção "Melhorias Futuras" do `README.md` para o detalhamento completo. Resumo priorizado:

1. Incorporar rankings Elo e FIFA históricos como feature contínua de força relativa.
2. Incorporar dados de elenco atual (valor de mercado, idade média, jogadores em ligas top-5).
3. Incorporar forma recente fora da Copa (eliminatórias, amistosos, torneios continentais).
4. Atualizar o dataset histórico com as edições de 2018 e 2022.
5. Explorar modelos de ranking/multiclasse que otimizem diretamente a ordenação do ranking.
6. Adicionar suíte de testes automatizados (`pytest`) e preparar deploy (Docker + WSGI).
