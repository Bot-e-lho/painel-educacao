"""DAG do Airflow: roda o pipeline do painel do IDEB uma vez por mês.

Cada etapa é uma task separada, então dá para ver no Airflow onde algo falhou
e reexecutar só aquela parte. O código das etapas fica em pipeline/, o mesmo
que você roda na linha de comando e que o GitHub Actions usa.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow.models.param import Param
from airflow.operators.bash import BashOperator

from airflow import DAG

PROJETO = os.getenv("PROJETO_DIR", "/opt/projeto")
PYTHON = os.getenv("PROJETO_PYTHON", "python")
FLAG = "{{ '--amostra' if params.amostra else '' }}"

with DAG(
    dag_id="painel_educacao",
    description="INEP -> lake (MinIO) -> DuckDB -> dbt -> Parquet",
    start_date=datetime(2026, 1, 1),
    schedule="@monthly",
    catchup=False,
    tags=["educacao", "dbt"],
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    params={"amostra": Param(True, type="boolean", description="Usar a amostra fictícia em vez do INEP")},
) as dag:

    def etapa(nome: str) -> BashOperator:
        return BashOperator(
            task_id=nome,
            bash_command=f"cd {PROJETO} && {PYTHON} -m pipeline.run {nome} {FLAG}",
        )

    etapa("ingest") >> etapa("load") >> etapa("transform") >> etapa("export")
