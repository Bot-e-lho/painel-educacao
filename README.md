# Painel da educação brasileira

Pipeline de dados que baixa os resultados do **IDEB por município** publicados pelo INEP,
trata e testa os dados com **dbt** e **DuckDB**, e alimenta um painel em **Streamlit**
(e uma versão em **Power BI**). Roda sozinho uma vez por mês pelo GitHub Actions.

**Painel:** _link do Streamlit aqui_

![Painel](docs/painel.png)

## O problema

Os dados do INEP são abertos, mas chegam em planilhas grandes, com linhas de título,
notas de rodapé, vírgula decimal, "-" e "ND" para valores ausentes, e a série histórica
espalhada em dezenas de colunas (uma por ano). Antes de responder qualquer pergunta,
alguém precisa limpar tudo isso. Este projeto automatiza esse trabalho e deixa os
indicadores prontos para leitura.

## Arquitetura

```mermaid
flowchart LR
    A[INEP<br/>planilhas .xlsx] -->|ingest| B[(Data lake<br/>bronze<br/>pasta local ou MinIO/S3)]
    B -->|load| C[(DuckDB<br/>schema raw)]
    C -->|dbt build| D[staging<br/>texto → tipos, colunas → linhas]
    D --> E[marts<br/>fato + dimensões + testes]
    E -->|export| F[Parquet]
    F --> G[Streamlit]
    F --> H[Power BI]
```

Orquestração: **Airflow** (local, em Docker) e **GitHub Actions** (execução mensal em produção).

## Modelo de dados

Modelagem dimensional (Star Schema).

| Tabela | Granularidade | Conteúdo |
|---|---|---|
| `fct_ideb` | município × rede × etapa × ano | IDEB, nota padronizada, rendimento, meta, se atingiu a meta, variação desde a edição anterior |
| `dim_municipio` | município | nome, UF, região |
| `dim_rede` | rede | estadual, municipal, pública |
| `dim_etapa` | etapa | anos iniciais, anos finais, ensino médio |

## Qualidade dos dados

O `dbt build` roda 21 testes a cada execução e o pipeline para se algum falhar:
chaves únicas e não nulas, integridade entre fato e dimensões, valores aceitos para
etapa e rede, e um teste que garante que todos os indicadores estão na escala oficial
(IDEB de 0 a 10, rendimento de 0 a 1). O CI roda o pipeline completo com uma amostra a cada push.

## Decisões

- **DuckDB em vez de um banco em servidor:** os dados cabem num arquivo, as consultas são rápidas e o custo é zero.
- **O leitor procura o cabeçalho** em vez de pular um número fixo de linhas, porque o layout das planilhas muda entre edições.
- **Tudo entra como texto na camada raw** e a conversão de tipos fica no dbt, onde é testada e documentada.
- **A rede "pública" fica marcada** (`eh_agregado_publico`), porque ela já soma estadual e municipal e não pode ser somada de novo.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts/gerar_amostra.py          # amostra fictícia, sem internet
python -m pipeline.run all --amostra     # ou "all" para os dados reais do INEP
streamlit run dashboard/app.py
```

Ambiente com Airflow e MinIO: `docker compose up -d --build`.

## Estrutura

```
pipeline/        ingestão, carga e exportação (Python)
transform/       projeto dbt: staging, marts, seeds e testes
dashboard/       painel em Streamlit
airflow/dags/    DAG mensal do Airflow
powerbi/         painel em Power BI e medidas DAX
config/          URLs das fontes
tests/           testes do Python (pytest)
.github/         CI e atualização mensal
```

## Fonte

INEP, resultados do IDEB por município. Dados públicos.
