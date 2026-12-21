"""Ponto de entrada do pipeline.

Exemplos:
    python -m pipeline.run all             # dados reais do INEP
    python -m pipeline.run all --amostra   # amostra fictícia (sem internet)
    python -m pipeline.run ingest          # só uma etapa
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
    """Usa o dbt instalado no mesmo ambiente do Python atual (venv), se existir."""
    nome = "dbt.exe" if os.name == "nt" else "dbt"
    candidato = Path(sys.executable).with_name(nome)
    return str(candidato) if candidato.exists() else "dbt"


def rodar_dbt() -> None:
    env = {**os.environ, "DUCKDB_PATH": str(CAMINHO_DUCKDB)}
    comando = [
        executavel_dbt(), "build",
        "--project-dir", str(PASTA_TRANSFORM),
        "--profiles-dir", str(PASTA_TRANSFORM),
    ]
    log.info("Rodando: %s", " ".join(comando))
    resultado = subprocess.run(comando, cwd=RAIZ, env=env)
    if resultado.returncode != 0:
        sys.exit("dbt build falhou: veja os testes que quebraram acima.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline do painel do IDEB")
    parser.add_argument("etapa", choices=[*ETAPAS, "all"], help="qual etapa rodar")
    parser.add_argument("--amostra", action="store_true", help="usa a amostra fictícia")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    fontes = carregar_fontes(amostra=args.amostra)
    lake = Lake()
    log.info("Lake: %s | DuckDB: %s", lake.descricao, CAMINHO_DUCKDB)

    etapas = ETAPAS if args.etapa == "all" else [args.etapa]
    for etapa in etapas:
        log.info("=== %s ===", etapa)
        if etapa == "ingest":
            ingerir(fontes, lake)
        elif etapa == "load":
            carregar(fontes, lake)
        elif etapa == "transform":
            rodar_dbt()
        elif etapa == "export":
            exportar(amostra=args.amostra)
    log.info("Pipeline concluído.")


if __name__ == "__main__":
    main()
