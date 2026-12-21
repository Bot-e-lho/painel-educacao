# mesmas etapas do pipeline/run.py, uma task por etapa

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
    params={"amostra": Param(True, type="boolean")},
) as dag:

    def etapa(nome: str) -> BashOperator:
        return BashOperator(
            task_id=nome,
            bash_command=f"cd {PROJETO} && {PYTHON} -m pipeline.run {nome} {FLAG}",
        )

    etapa("ingest") >> etapa("load") >> etapa("transform") >> etapa("export")
