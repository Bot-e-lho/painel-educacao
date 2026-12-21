"""Exporta as tabelas finais (marts) para Parquet, que o painel e o Power BI leem."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import duckdb

from .config import CAMINHO_DUCKDB, PASTA_MARTS

log = logging.getLogger(__name__)

TABELAS = ["dim_municipio", "dim_etapa", "dim_rede", "fct_ideb"]


def exportar(amostra: bool = False) -> list[str]:
    PASTA_MARTS.mkdir(parents=True, exist_ok=True)
    (PASTA_MARTS / "metadata.json").write_text(
        json.dumps(
            {
                "origem": "amostra" if amostra else "inep",
                "gerado_em": datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y"),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    arquivos = []
    with duckdb.connect(str(CAMINHO_DUCKDB), read_only=True) as con:
        for tabela in TABELAS:
            destino = PASTA_MARTS / f"{tabela}.parquet"
            con.execute(
                f"copy (select * from marts.{tabela}) to '{destino.as_posix()}' "
                "(format parquet, compression zstd)"
            )
            linhas = con.execute(f"select count(*) from marts.{tabela}").fetchone()[0]
            log.info("%s -> %s (%d linhas)", tabela, destino.name, linhas)
            arquivos.append(str(destino))
    return arquivos
