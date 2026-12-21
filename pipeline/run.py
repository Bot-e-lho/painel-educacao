"""
python -m pipeline.run all              -> dados do INEP
python -m pipeline.run all --amostra    -> amostra fictícia
python -m pipeline.run load             -> só uma etapa
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

from .config import CAMINHO_DUCKDB, PASTA_TRANSFORM, RAIZ, carregar_fontes
from .export import exportar
from .ingest import ingerir
from .load import carregar
from .storage import Lake

log = logging.getLogger("pipeline")

ETAPAS = ["ingest", "load", "transform", "export"]


def executavel_dbt() -> str:
    # pega o dbt do mesmo venv (no airflow e com o conda ativo dava pau chamando só "dbt")
    nome = "dbt.exe" if os.name == "nt" else "dbt"
    candidato = Path(sys.executable).with_name(nome)
    return str(candidato) if candidato.exists() else "dbt"


def rodar_dbt() -> None:
    comando = [
        executavel_dbt(), "build",
        "--project-dir", str(PASTA_TRANSFORM),
        "--profiles-dir", str(PASTA_TRANSFORM),
    ]
    log.info("rodando: %s", " ".join(comando))
    env = {**os.environ, "DUCKDB_PATH": str(CAMINHO_DUCKDB)}
    if subprocess.run(comando, cwd=RAIZ, env=env).returncode != 0:
        # para aqui pra não exportar dado com teste quebrado
        sys.exit("dbt build falhou, olha os testes acima.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline do IDEB")
    parser.add_argument("etapa", choices=[*ETAPAS, "all"])
    parser.add_argument("--amostra", action="store_true", help="usa a amostra fictícia")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    fontes = carregar_fontes(amostra=args.amostra)
    lake = Lake()
    log.info("lake: %s | duckdb: %s", lake.descricao, CAMINHO_DUCKDB)

    for etapa in ETAPAS if args.etapa == "all" else [args.etapa]:
        log.info("=== %s ===", etapa)
        if etapa == "ingest":
            ingerir(fontes, lake)
        elif etapa == "load":
            carregar(fontes, lake)
        elif etapa == "transform":
            rodar_dbt()
        elif etapa == "export":
            exportar(amostra=args.amostra)

    log.info("pronto.")


if __name__ == "__main__":
    main()
