# 📊 Painel da educação brasileira

![CI](https://github.com/Bot-e-lho/painel-educacao/actions/workflows/ci.yml/badge.svg)

Pipeline que pega os resultados do **IDEB por município** publicados pelo INEP, limpa, modela e testa os dados, e mostra tudo num painel onde dá pra comparar cada município com a média do estado e do país.

🔗 **Painel online:** [painel-ed.streamlit.app](https://painel-ed.streamlit.app)

![Painel](docs/painel.png)

---

## Por que esse projeto

Os dados do INEP são abertos, mas não são fáceis de usar. Cada planilha tem linhas de título antes do cabeçalho (e a quantidade muda de uma edição pra outra), notas de rodapé no final, vírgula como decimal, `-` e `ND` no lugar de valores ausentes, e a série histórica inteira espalhada em colunas, uma por ano.

Queria um pipeline que resolvesse isso de forma automática e confiável, e que rodasse sozinho todo mês.

## Como funciona

```mermaid
flowchart LR
    A[INEP<br/>planilhas] -->|ingest| B[(lake<br/>bronze)]
    B -->|load| C[(DuckDB<br/>raw)]
    C -->|dbt| D[staging]
    D --> E[marts<br/>+ testes]
    E -->|export| F[Parquet]
    F --> G[Streamlit]
    F --> H[Power BI]
```

1. **ingest:** baixa os arquivos e guarda o zip original no lake (pasta local ou MinIO, que usa a mesma API do S3)
2. **load:** encontra o cabeçalho de cada planilha e carrega tudo como texto no DuckDB
3. **transform:** o dbt converte os tipos, transforma as colunas de ano em linhas e monta o modelo final
4. **export:** salva as tabelas em Parquet, que é o que o painel e o Power BI leem

O mesmo comando roda localmente, no CI, no Airflow e no GitHub Actions (que atualiza os dados todo dia 5).

![Linhagem do dbt](docs/lineage.png)

## Modelo de dados

Star schema, com uma tabela fato e três dimensões:

| Tabela | Uma linha por | O que tem |
|---|---|---|
| `fct_ideb` | município × rede × etapa × ano | IDEB, nota padronizada, rendimento, meta, se atingiu a meta e variação desde a edição anterior |
| `dim_municipio` | município | nome, UF e região |
| `dim_rede` | rede | estadual, municipal, pública |
| `dim_etapa` | etapa | anos iniciais, anos finais, ensino médio |

## Qualidade dos dados

São 21 testes no dbt (chaves únicas, integridade entre fato e dimensões, valores aceitos e um teste que confere se os indicadores estão na escala certa). Se algum falha, o pipeline para antes de exportar, então dado quebrado não chega no painel.

O CI roda o pipeline inteiro com uma amostra fictícia a cada push.

## Algumas decisões

- **DuckDB** em vez de um banco num servidor: os dados cabem num arquivo, é rápido pra análise e não tem custo.
- **Procurar o cabeçalho pelo nome da coluna**, e não pular um número fixo de linhas, porque o layout muda entre edições.
- **Tudo entra como texto** e a conversão acontece no dbt, onde dá pra testar.
- A rede **pública** já é a soma de estadual e municipal. Deixei isso marcado no modelo pra ninguém somar de novo e contar em dobro.

## Rodando localmente

```bash
python -m venv .venv
source .venv/bin/activate        # windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts/gerar_amostra.py
python -m pipeline.run all --amostra     # sem --amostra usa os dados do INEP
streamlit run dashboard/app.py
```

Com Airflow e MinIO:

```bash
cp .env.example .env    # e troque a senha
docker compose up -d --build
```

Airflow em `localhost:8080` e MinIO em `localhost:9001`.

## Estrutura

```
pipeline/      ingestão, carga e exportação
transform/     projeto dbt (staging, marts, seeds, testes)
dashboard/     painel em Streamlit
airflow/       DAG mensal
powerbi/       versão em Power BI
tests/         testes do Python
```

## Stack

Python · SQL · dbt · DuckDB · Airflow · MinIO · Streamlit · Power BI · Docker · GitHub Actions

---

Dados: [INEP, resultados do IDEB](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados)
