from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "data"
PASTA_MARTS = PASTA_DADOS / "marts"
PASTA_TRANSFORM = RAIZ / "transform"
CAMINHO_DUCKDB = Path(os.getenv("DUCKDB_PATH", PASTA_DADOS / "warehouse.duckdb"))


@dataclass(frozen=True)
class Fonte:
    nome: str
    etapa: str
    url: str


def carregar_fontes(amostra: bool = False) -> list[Fonte]:
    arquivo = RAIZ / "config" / ("fontes_amostra.yml" if amostra else "fontes.yml")
    with open(arquivo, encoding="utf-8") as f:
        conteudo = yaml.safe_load(f)
    return [Fonte(**item) for item in conteudo["fontes"]]
